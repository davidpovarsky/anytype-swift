import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/engine-revision-bookmark-identity-preclaim-r1/native-retained-controls-r1/baseline/actual-outcome-intake-r1/complete-raw-read-r1")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","634169173d4c9f9c888f1aabee9133123a37c8d91326f5e0ecb076651fe2e471"),("launch-actual-failure-read-r1.py","8f76878b9059b747703377f5c3aa5324eea8d05d6b8818c3e98faf936bec7d9d"),("whole-original-reader-inverse-r1.json","29abf5e40114dfab783db696242a31349a9c42e4b296a61c4e79353d5ef2ae07"),("root-one-original-complete-raw-read-grant-r1.json","33d4ad545e985b79c336d5068f5f37cf9e281fad356a0116eec88527dfbb9073")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_02b99b6412d8","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 33d4ad545e985b79c336d5068f5f37cf9e281fad356a0116eec88527dfbb9073 one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="33d4ad545e985b79c336d5068f5f37cf9e281fad356a0116eec88527dfbb9073",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
