import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/baseline-r3-independent-custody-r1")
SELF=P/"authorized-one-custody-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("read-current-originals-r1.py","71e9c28404d64c8988ff4d0e96836c50f32b508bbaaf317afb40a4ca1442d749"),("launch-current-originals-r1.py","f15d6b16e06f8489c1f7ec38cf9b0ce829a96a628b112b2624b20d98eea673af"),("whole-source-inverse-r1.json","f2407f9ccc8e638465b246b54a489567b2a01f208e4e575e25d12f07ca452aa9"),("root-one-original-r3-custody-read-grant-r1.json","faa2a1c11d15c9d6d51c89220aed9e7a41be7d9372de0e25593dc6812019fbd4")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("execution","root-one-custody-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_FAILURE_COMPLETE_CUSTODY_READ_ONLY","originalNativeJob":"job_b33cbbcdaf89","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root faa2a1c11d15c9d6d51c89220aed9e7a41be7d9372de0e25593dc6812019fbd4 one original bounded complete custody read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="faa2a1c11d15c9d6d51c89220aed9e7a41be7d9372de0e25593dc6812019fbd4",automaticRetry=False,resourceRelease=False)
with (P/"root-one-custody-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-current-originals-r1.py")])
