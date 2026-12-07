import pathlib,hashlib,json,os,sys,datetime,stat
d=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/synchronized-dictionary-release-preclaim/failure-custody-r2-current-peers/independent-closure-r1")
expected={"launch-own-observer-closure-r1.py":(6959,"807dff0ee252ec444a88d695010b9d7d7ee665cd94d0fbf9980d5a5d3d552cf6"),"read-own-observer-closure-r1.py":(799,"a3edfd25334bf02cc566a8424d7f9af3f7d61db9b0188ecc3ed09d6846a95a7a"),"root-authorized-own-observer-closure-request-r1.json":(1062,"044e0ee9bb8ac098c9203f358bab9effee5f8f9d109ccb3a99b561313b737f27")}
for name,(n,h) in expected.items():
 p=d/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and s.st_uid==0
 b=p.read_bytes();assert len(b)==n and hashlib.sha256(b).hexdigest()==h
assert not os.path.lexists(d/"own-observer-closure-execution-r1")
p=d/"one-own-observer-closure-invocation-intent-r1.json";assert not os.path.lexists(p)
with p.open("x") as f:json.dump({"atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"scope":"One exact71206 PID/PGID zero-signal check only","launcherSHA256":expected["launch-own-observer-closure-r1.py"][1],"requestSHA256":expected["root-authorized-own-observer-closure-request-r1.json"][1],"automaticRetry":False,"nativeInvocations":0,"resourceRelease":False},f,indent=2);f.write("\n")
p=d/"authorized-own-observer-closure-invocation-r1.py";assert not os.path.lexists(p)
with p.open("xb") as f:f.write(pathlib.Path(__file__).read_bytes())
os.execv(sys.executable,[sys.executable,str(d/"launch-own-observer-closure-r1.py")])
