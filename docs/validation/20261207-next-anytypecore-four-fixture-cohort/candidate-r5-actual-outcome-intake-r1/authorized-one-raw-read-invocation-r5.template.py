import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-actual-outcome-intake-r1")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","5459baf61e4b1544cf08f46c23656586fde92f6a58bb7b219df11a23adf0d0d2"),("launch-actual-failure-read-r1.py","8dccfe10817bbe372fe588622d33218b69679da85407e05559e14144c3cde2ee"),("whole-original-reader-inverse-r1.json","8dcfeac5e9dbf35ac4b0f34c6ee4d9fca474f582cfa99ea49e26398769cbd0ee"),("root-one-original-full-candidate-raw-read-grant-r5.json","ad2a88860e87a44dc5eb8f7ab1b90e06d0c9d90f8fd806d9e532cef0b6b11211")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_f1c47ee3e366","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root ad2a88860e87a44dc5eb8f7ab1b90e06d0c9d90f8fd806d9e532cef0b6b11211 one original bounded raw read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="ad2a88860e87a44dc5eb8f7ab1b90e06d0c9d90f8fd806d9e532cef0b6b11211",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
