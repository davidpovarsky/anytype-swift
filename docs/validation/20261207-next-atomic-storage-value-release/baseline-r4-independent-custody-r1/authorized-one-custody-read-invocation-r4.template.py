import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/baseline-r4-independent-custody-r1")
SELF=P/"authorized-one-custody-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("read-current-originals-r1.py","94ea0fbbf0f40823fa2e770b32758465332bbdc507470d4fbf5a79c00f14ad66"),("launch-current-originals-r1.py","b8da9fe2e43b50ab16b03c04336bb91b7687ad866791c50199a6b15d0216ddb4"),("whole-original-custody-reader-inverse-r1.json","660fbdbf3ec1bd229cc8490e9b9b26d7a561abae88b508db83daba230508cc98"),("root-one-original-atomic-r4-custody-read-grant-r1.json","a42e50b6e69e8ba105e0f26d516d0e19d843b16dc73aa511312561650c28a153")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("execution/stdout.txt","execution/stderr.txt","execution","execution/receipt.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_ATOMIC_FULL_CUSTODY_READ_ONLY","originalNativeJob":"job_ca713065e43d","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root a42e50b6e69e8ba105e0f26d516d0e19d843b16dc73aa511312561650c28a153 one original full archive and witness read; no native replay"}
record.update(agent_id="agent-8af61d3d52e94198b2d2a0e250635bbb",run="chat-f4487ab8e6b34c8dabbdda5d676e76ed",grantSHA256="a42e50b6e69e8ba105e0f26d516d0e19d843b16dc73aa511312561650c28a153",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-current-originals-r1.py")])
