import pathlib,hashlib,json,os,sys,datetime
P=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/atomic-storage-release-preclaim/candidate-r6-actual-result-observation-r1")
SELF=P/"authorized-one-raw-read-invocation-r6.py"
actual=pathlib.Path(__file__).read_bytes()
assert not os.path.lexists(SELF)
with SELF.open("xb") as f:f.write(actual)
for n,h in (("actual-failure-mac1-r2.py","b4d7813345c74d455192970bbfda8df835287faec2d2200a4b32a48ed5369aa2"),("launch-actual-failure-read-r1.py","00049b3b6203658ed4fb7781ece8e09de4c192c46d60c5041f48c3eeb57a8dc8"),("whole-original-raw-reader-inverse-r1.json","d0701cfeab568a0c19cf2839ff15c641b37dcdec2be0511d689a0f1732e6af9a"),("root-one-original-candidate-r6-raw-read-grant-r1.json","04f9b6e4ea17f8da655b7ce2da367e0b6bfd53a56e8aa8376469887a441c564a")):
 assert hashlib.sha256((P/n).read_bytes()).hexdigest()==h
for n in ("actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json","root-one-read-invocation-intent-r1.json"):
 assert not os.path.lexists(P/n),n
record={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"pid":os.getpid(),"pgid":os.getpgrp(),"ppid":os.getppid(),"kind":"AUTHORIZED_ORIGINAL_CANDIDATE_RAW_READ_ONLY","originalNativeJob":"job_e9b8885e40b2","nativeInvocationCount":0,"sourceSHA256":hashlib.sha256(actual).hexdigest(),"authorization":"Root 04f9b6e4ea17f8da655b7ce2da367e0b6bfd53a56e8aa8376469887a441c564a one original bounded raw read; no native replay"}
record.update(agent_id="agent-8af61d3d52e94198b2d2a0e250635bbb",run="chat-f4487ab8e6b34c8dabbdda5d676e76ed",grantSHA256="04f9b6e4ea17f8da655b7ce2da367e0b6bfd53a56e8aa8376469887a441c564a",automaticRetry=False,resourceRelease=False)
with (P/"root-one-read-invocation-intent-r1.json").open("x") as f:json.dump(record,f,sort_keys=True);f.write("\n")
os.execv(sys.executable,[sys.executable,str(P/"launch-actual-failure-read-r1.py")])
