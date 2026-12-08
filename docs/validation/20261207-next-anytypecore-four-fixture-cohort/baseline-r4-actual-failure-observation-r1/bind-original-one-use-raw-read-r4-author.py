import os,sys,json,hashlib,ast,datetime
from pathlib import Path
I=json.loads(sys.argv[1])
A=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/anytypecore-four-fixture-cohort-preclaim")
P=A/"baseline-r4-actual-failure-observation-r1";OLD=A/"baseline-r3-actual-failure-observation-r1/authorized-one-raw-read-invocation-r1.py"
b=OLD.read_bytes();assert hashlib.sha256(b).hexdigest()=="3a4984548f2d8e24013bcb951c55bef7111939b582997db99a49620bf4e7beb4"
g=P/"root-one-original-complete-raw-read-r4.json";gb=g.read_bytes();assert len(gb)==7065 and hashlib.sha256(gb).hexdigest()=="8fe2c55c873b1a3e26a94d712ed50b99d7c70ff3faafd2780d23ffee6cceff5f"
grant=json.loads(gb);assert grant["maximumInvocations"]==1 and grant["status"]=="ONE_ORIGINAL_COMPLETE_RAW_READ_AUTHORIZED" and not grant["NativeAuthorized"] and not grant["automaticRetry"]
for v in grant["sources"]:
 q=Path(v["path"]);bb=q.read_bytes();assert len(bb)==v["bytes"] and hashlib.sha256(bb).hexdigest()==v["sha256"]
for n in ("authorized-one-raw-read-invocation-r1.py","authorized-one-raw-read-invocation-r4.template.py","root-one-read-invocation-intent-r1.json","actual-failure-mac1-r2.stdout","actual-failure-mac1-r2.stderr","actual-failure-mac1-r2.json","actual-failure-audit-transport-r2.json"):
 assert not os.path.lexists(P/n),n
child=b
steps=[]
for old,new,count in I["operations"]:
 a=old.encode();z=new.encode();assert child.count(a)==count and not child.count(z)
 before=child;child=child.replace(a,z);assert child.replace(z,a)==before
 steps.append({"old":old,"new":new,"exactOccurrences":count,"beforeSHA256":hashlib.sha256(before).hexdigest(),"afterSHA256":hashlib.sha256(child).hexdigest()})
reverse=child
for old,new,count in reversed(I["operations"]):
 a=old.encode();z=new.encode();assert reverse.count(z)==count;reverse=reverse.replace(z,a)
assert reverse==b and child.decode()==I["expectedBody"];ast.parse(child.decode())
def meta(p,x):return {"path":str(p),"bytes":len(x),"sha256":hashlib.sha256(x).hexdigest(),"gitBlobSHA":hashlib.sha1(b"blob "+str(len(x)).encode()+b"\0"+x).hexdigest()}
written=[]
def write(p,x):
 with p.open("xb") as f:f.write(x)
 assert p.read_bytes()==x;written.append(dict(meta(p,x),body=x.decode()))
target=P/"authorized-one-raw-read-invocation-r4.template.py";write(target,child)
proof={"schema":"pinkha.original-one-use-raw-reader-invoker-inverse/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"original":meta(OLD,b),"derivative":meta(target,child),"grant":meta(g,gb),"originalBody":b.decode(),"newBody":child.decode(),"operations":steps,"wholeForwardAndReverseExact":True,"runtimeNotExecuted":True,"oneUseSelfFileAndIntentAbsent":True,"actualOutputPathsAbsent":True,"noAddedHelpersOrObservationMechanism":True,"preservedOriginalSequence":"create-exclusive actual source; validate exact source/grant hashes; require all outputs absent; create-exclusive intent; same-PID exec original launcher"}
write(P/"one-use-invoker-original-inverse-r4.json",(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode())
write(P/"bind-original-one-use-raw-read-r4-author.py",Path(__file__).read_bytes())
assert OLD.read_bytes()==b and g.read_bytes()==gb
print(json.dumps({"written":written,"grant":dict(meta(g,gb),body=gb.decode()),"actualInvoked":False},sort_keys=True))
