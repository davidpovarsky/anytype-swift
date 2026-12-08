import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r4-original-xcresult-read-r1")
SELF=P/"authorized-one-original-xcresult-read-r4.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (('read-xcresult-summary-r4.py', '0a0002d1c6038f2477f27677d9116d9f7d02bebad6440f6ce7c659fce421c068'), ('read-xcresult-tests-r4.py', '0818a99297a16cea485a85b908c64e7cfc9b54ff6c2ba435d91ea4724e6c021a'), ('launch-original-xcresult-read-r4.template.py', 'ecf1498e413c3c315b8c8b16828275a0064734c373c8e207738ed9e0833cc9c0'), ('whole-original-source-inverse-r4.json', 'a232163f5510f0296972eff27fb139761762d4e954a98301cedc937aa243e23c'), ('root-one-original-xcresult-read-r4.json', 'c7505d887c289cb942188effb10896f8a4318b39073a0a69ec9a77a3d402122c')):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ('xcresult-summary-r4.stdout', 'xcresult-summary-r4.stderr', 'xcresult-summary-r4.json', 'xcresult-tests-r4.stdout', 'xcresult-tests-r4.stderr', 'xcresult-tests-r4.json', 'original-xcresult-read-transport-r4.json', 'root-one-xcresult-read-invocation-intent-r4.json'):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_XCRESULT_READ_ONLY","originalNativeJob":"job_8d12acd3e1c8","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root c7505d887c289cb942188effb10896f8a4318b39073a0a69ec9a77a3d402122c one original bounded XCResult summary/tests read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="c7505d887c289cb942188effb10896f8a4318b39073a0a69ec9a77a3d402122c",automaticRetry=False,resourceRelease=False)
with (P/"root-one-xcresult-read-invocation-intent-r4.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-original-xcresult-read-r4.template.py")])
