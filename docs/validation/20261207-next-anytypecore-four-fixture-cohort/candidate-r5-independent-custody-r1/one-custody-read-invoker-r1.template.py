import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim/candidate-r5-independent-custody-r1")
SELF=P/"authorized-one-custody-read-invocation-r1.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("read-current-originals-r1.py","3321b84f5d91a5902156624ca95da057c00e9a5fa363eb1970a4b2fd4716f0c7"),("launch-current-originals-r1.py","6901d4e547d2897f2db391619a58bea03d4f2fc78a24520a66f849b0871b40be"),("whole-source-inverse-r1.json","4b2a12052462f63fabd2871a7b4b58f5cb4b8ff2c1daa60b3470740626b63317"),("root-one-original-core40-r5-custody-read-r1.json","8841f287596c6c2835f3d579b1970f5d306864673a37af74315a7d56494f46ae")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("execution","root-one-custody-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_CANDIDATE_COMPLETE_CUSTODY_READ_ONLY","originalNativeJob":"job_f1c47ee3e366","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 8841f287596c6c2835f3d579b1970f5d306864673a37af74315a7d56494f46ae one original bounded complete custody read; no native replay"}
record.update(agent_id="agent-e5f3e53795564c35a8d9e0db3f7368b4",run="chat-3c33b21eeb3f4aae90058dc1f3074308",grantSHA256="8841f287596c6c2835f3d579b1970f5d306864673a37af74315a7d56494f46ae",automaticRetry=False,resourceRelease=False)
with (P/"root-one-custody-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-current-originals-r1.py")])
