import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-actual-result-observation-r1")
SELF=P/"authorized-one-raw-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","85a1bce47bb7fbbc7facd045412be7ebf8b5cacdba9ad7eb95bcf05b6498c0e6"),("launch-actual-failure-read-r1.py","a0445f3c2707ab18a8c5a03eb05e2a60d4b0e09028435bb02c6247541dc4b6e8"),("whole-original-raw-reader-inverse-r1.json","30108ff9cc02f4df1deec2bbcd521da77363b89ac5ffeb91c1b72743b43078ca"),("root-one-original-atomic-complete-raw-read-r4.json","5fa490507846bdbd4239eff5f5eef4158304927d04076997e22f71a955aca1e3")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","originalNativeJob":"job_ca713065e43d","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 5fa490507846bdbd4239eff5f5eef4158304927d04076997e22f71a955aca1e3 one original bounded raw read; no native replay"}
record.update(agent_id="agent-8af61d3d52e94198b2d2a0e250635bbb",run="chat-f4487ab8e6b34c8dabbdda5d676e76ed",grantSHA256="5fa490507846bdbd4239eff5f5eef4158304927d04076997e22f71a955aca1e3",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
