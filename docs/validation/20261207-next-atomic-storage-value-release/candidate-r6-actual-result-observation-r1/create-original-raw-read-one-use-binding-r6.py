import ast,datetime,difflib,hashlib,json,os,stat,subprocess,re,sys
from pathlib import Path
B=Path("/mnt/development/projects/evidence/pinkha-next-255b921a");A=B/"atomic-storage-release-preclaim"
P=A/"baseline-r4-actual-result-observation-r1";D=A/"candidate-r6-actual-result-observation-r1"
GRANT_NAME="root-one-original-candidate-r6-raw-read-grant-r1.json";GRANT_SHA="04f9b6e4ea17f8da655b7ce2da367e0b6bfd53a56e8aa8376469887a441c564a"
author_parent=A/"native-outer-r3-current-engine-identity/create-root-review-binding-r1.py"
ab=author_parent.read_bytes();assert len(ab)==43985 and hashlib.sha256(ab).hexdigest()=="7852da99fe7eee5f66fc0361893fa81efcb43cb916d3f10f43c2d596fe8f82eb"
names={"sha","blob","ident","read","info","encoded","transform","functions","reviews"}
defs=[x for x in ast.parse(ab).body if isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef))and x.name in names];assert len(defs)==9
exec(compile(ast.Module(body=defs,type_ignores=[]),str(author_parent),"exec"),globals())
parent=P/"authorized-one-raw-read-invocation-r1.py";b=read(parent)
assert len(b)==1948 and sha(b)=="727391a638d361444ea55b1b78c35c12626149e63e8daef99d666111fca14ac3"
grantp=D/GRANT_NAME;gb=read(grantp);assert sha(gb)==GRANT_SHA
for name,h in [("actual-failure-mac1-r2.py","b4d7813345c74d455192970bbfda8df835287faec2d2200a4b32a48ed5369aa2"),("launch-actual-failure-read-r1.py","00049b3b6203658ed4fb7781ece8e09de4c192c46d60c5041f48c3eeb57a8dc8"),("whole-original-raw-reader-inverse-r1.json","d0701cfeab568a0c19cf2839ff15c641b37dcdec2be0511d689a0f1732e6af9a"),("complete-terminal-and-source-public-readback-r6.json","89830981d5f018a43824bf67e3bfc73a375f5776e7cc4ec675f845b0fa88f55d")]:
 assert sha(read(D/name))==h
ops=[
(str(P),str(D),1),
("authorized-one-raw-read-invocation-r1.py","authorized-one-raw-read-invocation-r6.py",1),
("85a1bce47bb7fbbc7facd045412be7ebf8b5cacdba9ad7eb95bcf05b6498c0e6","b4d7813345c74d455192970bbfda8df835287faec2d2200a4b32a48ed5369aa2",1),
("a0445f3c2707ab18a8c5a03eb05e2a60d4b0e09028435bb02c6247541dc4b6e8","00049b3b6203658ed4fb7781ece8e09de4c192c46d60c5041f48c3eeb57a8dc8",1),
("30108ff9cc02f4df1deec2bbcd521da77363b89ac5ffeb91c1b72743b43078ca","d0701cfeab568a0c19cf2839ff15c641b37dcdec2be0511d689a0f1732e6af9a",1),
("root-one-original-atomic-complete-raw-read-r4.json",GRANT_NAME,1),
("5fa490507846bdbd4239eff5f5eef4158304927d04076997e22f71a955aca1e3",GRANT_SHA,3),
("job_ca713065e43d","job_e9b8885e40b2",1),
("AUTHORIZED_ORIGINAL_FAILURE_READ_ONLY","AUTHORIZED_ORIGINAL_CANDIDATE_RAW_READ_ONLY",1)]
child,inverse=transform(parent,b,ops)
assert functions(child)==functions(b)=={}
for x in [b'assert not os.path.lexists(SELF)',b'SELF.open("xb")',b'.open("x")',b'os.execv(sys.executable',b'automaticRetry=False',b'resourceRelease=False']:assert x in child
for name in ["authorized-one-raw-read-invocation-r6.py","root-one-read-invocation-intent-r1.json","actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json"]:assert not os.path.lexists(D/name),name
ip=D/"authorized-one-raw-read-invocation-r6.template.py"
proof={"schema":"pinkha.atomic-candidate-r6-original-raw-reader-one-use-binding/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"parent":info(parent),"originalNineAuthorHelpers":info(author_parent),"wholeLiteralInverse":inverse,"literalOperations":len(ops),"child":info(ip,child),"grant":info(grantp),"originalExclusiveSourceCopyMarkerAndExecFlowUnchanged":True,"originalReaderAndLauncherFrozen":True,"originalNativeJob":"job_e9b8885e40b2","maximumRawReadInvocations":1,"NativeInvocations":0,"MacActions":0,"currentSourceCommitmentMiB":[160,256],"original192MiBRSSWithin256":True,"automaticRetry":False,"resourceRelease":False,"complete22WitnessContentQualified":False,"completeArchiveLiveCustodyQualified":False}
outputs={ip:child,D/"one-use-raw-read-invoker-r6.diff":"".join(difflib.unified_diff(b.decode().splitlines(True),child.decode().splitlines(True),fromfile=str(parent),tofile=str(ip))).encode(),D/"one-use-raw-read-invoker-whole-inverse-r6.json":encoded(proof),D/"create-original-raw-read-one-use-binding-r6.py":read(__file__)}
for p in outputs:assert not os.path.lexists(p),str(p)
for p,z in outputs.items():
 with p.open("xb")as f:f.write(z);f.flush();os.fsync(f.fileno())
 assert read(p)==z
rows=[info(p)for p in outputs]+[info(grantp),info(D/"root-complete-original-raw-reader-and-public-review-r6.json"),info(D/"complete-terminal-and-source-public-readback-r6.json")]
index={"schema":"pinkha.atomic-candidate-r6-one-raw-read-source-publication/1","parentCommit":"58ca43e8652c75981d72fa8eb67d627bff4c9730","rows":rows,"fileCount":len(rows),"totalBytes":sum(x["bytes"]for x in rows),"NativeInvocations":0,"MacActions":0}
indexp=D/"one-raw-read-final-publication-input-r6.json"
with indexp.open("xb")as f:f.write(encoded(index));f.flush();os.fsync(f.fileno())
print(json.dumps({"invoker":info(ip),"fullSource":child.decode(),"proof":info(D/"one-use-raw-read-invoker-whole-inverse-r6.json"),"rows":rows,"index":info(indexp),"fileCountIncludingIndex":len(rows)+1,"totalIncludingIndex":sum(x["bytes"]for x in rows)+len(read(indexp)),"MacActions":0,"NativeInvocations":0}))
