import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/candidate-r6-independent-custody-r1")
SELF=P/"authorized-one-custody-read-invocation-r6.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("read-current-originals-r1.py","8975cef6790125ba2706d1a001314b31401252f895c41b188e610794b52095c2"),("launch-current-originals-r1.py","f499936ed20c42c0add8c531423cc09ca0f1e6442481de5173f3dfac1bc942d1"),("whole-original-candidate-custody-inverse-r1.json","a00a2e2e463c30ff78736a75891eb9c986d5520f47674388f1375ba6276c942e"),("root-one-original-atomic-candidate-r6-custody-read-r1.json","ff12cb8090e6fb90287099eef4ec4fff579c3392188a8d5483efb2d995eaa38f")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("execution/stdout.txt","execution/stderr.txt","execution","execution/receipt.json","root-one-read-invocation-intent-r6.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_ATOMIC_FULL_CUSTODY_READ_ONLY","originalNativeJob":"job_e9b8885e40b2","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root ff12cb8090e6fb90287099eef4ec4fff579c3392188a8d5483efb2d995eaa38f one original full archive and witness read; no native replay"}
record.update(agent_id="agent-8af61d3d52e94198b2d2a0e250635bbb",run="chat-f4487ab8e6b34c8dabbdda5d676e76ed",grantSHA256="ff12cb8090e6fb90287099eef4ec4fff579c3392188a8d5483efb2d995eaa38f",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r6.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-current-originals-r1.py")])
