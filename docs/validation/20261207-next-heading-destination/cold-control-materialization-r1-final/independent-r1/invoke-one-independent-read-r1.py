import pathlib,hashlib,json,os,datetime,stat
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/heading-destination-preclaim/cold-control-materialization-r1-final/independent-r1")
expected={
 "cold-control-independent-read-r1.py":(18158,"ad47df02f97227ef41ae1e26ab5b853abd6865271942e850105d2b3241970369"),
 "launch-cold-control-independent-read-r1.py":(7316,"ba329808543cb255cac5cf87aa12601c8fc0b28ac624ad07237b2b5b9c00685a"),
 "root-one-cold-control-independent-read-grant-r1.json":(2643,"aff017b2c548440dafcabd42b6438c43d8e1701c96fbbef01fae87d3a387c3f6"),
 "exclusive-independent-read-intent-r1.json":(677,"427eade998b3f787f9605ccc2f5153c9507a2b38544cc60f79e207d9d99339ab")}
for name,(size,digest) in expected.items():
 p=D/name;s=p.lstat();b=p.read_bytes()
 assert stat.S_ISREG(s.st_mode) and not p.is_symlink() and len(b)==s.st_size==size and hashlib.sha256(b).hexdigest()==digest
for name in ["cold-control-independent-read-r1-transport.json","cold-control-independent-read-r1-stdout.bin","cold-control-independent-read-r1-stderr.bin","cold-control-independent-closure-r1.json","cold-controller-stage-r1.json","independent-read-started-r1.json"]:
 assert not os.path.lexists(D/name),name
record={"schema":"pinkha-heading-cold-independent-read-started/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"grantSHA256":expected["root-one-cold-control-independent-read-grant-r1.json"][1],"intentSHA256":expected["exclusive-independent-read-intent-r1.json"][1],"count":1,"nativeInvocations":0,"state":"ONE_ORIGINAL_LAUNCHER_EXEC_NOW"}
with (D/"independent-read-started-r1.json").open("x") as f:json.dump(record,f,sort_keys=True,indent=2);f.write("\n")
os.execv("/usr/bin/python3",["/usr/bin/python3",str(D/"launch-cold-control-independent-read-r1.py")])
