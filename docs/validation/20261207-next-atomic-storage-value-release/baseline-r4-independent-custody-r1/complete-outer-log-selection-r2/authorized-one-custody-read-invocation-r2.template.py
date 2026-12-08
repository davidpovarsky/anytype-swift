import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-independent-custody-r1/complete-outer-log-selection-r2")
SELF=P/"authorized-one-custody-read-invocation-r2.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("read-current-originals-r2.py","06961bdb605e745926a704f54754cf2a602121faccaec766c187715e71cec1e2"),("launch-current-originals-r2.py","d0bbaaf3345981567a6101c579f7314192b3b06652c454b6fa204cc4fc3703a3"),("whole-original-three-file-selection-inverse-r2.json","d7d23e274e58488cf7b5ee28bc2634d89174f034f01d039c577123a645528e5d"),("root-one-original-atomic-r4-custody-read-r2.json","f365bf97a61e19bbfa515f16cac218d6b9a0056827139aec17a9a3fcc1af8da4")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("execution/stdout.txt","execution/stderr.txt","execution","execution/receipt.json","root-one-read-invocation-intent-r2.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_ATOMIC_FULL_CUSTODY_READ_ONLY","originalNativeJob":"job_ca713065e43d","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root f365bf97a61e19bbfa515f16cac218d6b9a0056827139aec17a9a3fcc1af8da4 one original full archive and witness read; no native replay"}
record.update(agent_id="agent-8af61d3d52e94198b2d2a0e250635bbb",run="chat-f4487ab8e6b34c8dabbdda5d676e76ed",grantSHA256="f365bf97a61e19bbfa515f16cac218d6b9a0056827139aec17a9a3fcc1af8da4",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r2.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-current-originals-r2.py")])
