#!/usr/bin/env python3
"""Additional GCP source controls for complete member framing; no Mac or Native."""
from pathlib import Path
import ast,copy,hashlib,json,os,resource,signal,datetime,types
D=Path("/mnt/development/projects/evidence/pinkha-next-255b921a/root-supervisor-receipt-allocation-source-r5")
C=D/"control-original-supervisor-nested-framing-r5-r1.py"
cs=C.read_text()
assert hashlib.sha256(cs.encode()).hexdigest()=="f76f2a16fd78fa5a2022b7358320d4af83751bfd208a81a59f77864b702c8ddd"
n={"__file__":str(C)}
exec(compile(cs.split("if len(sys.argv)==3")[0],"original-GCP-definitions-only","exec"),n)
resource.setrlimit(resource.RLIMIT_AS,(256*1024**2,256*1024**2))
signal.alarm(50)
paths=(n["ORIGINAL"],n["DERIVATIVE"])
def function(path,name):
 s=path.read_text()
 node=next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==name)
 return ast.get_source_segment(s,node)
producer=D/"run_original_revision_bookmarks.receipt-nested-framing-r1.py"
assert hashlib.sha256(producer.read_bytes()).hexdigest()=="f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f"
oldproducer=D.parent/"root-supervisor-receipt-allocation-source-r3/receipt-producer-r1/run_original_revision_bookmarks.receipt-compact.py"
assert hashlib.sha256(oldproducer.read_bytes()).hexdigest()=="576616651edccdabb93a1ef46a4b9aa22195e40d9932bed9f21221675127b23d"
putters=[]
for p in (oldproducer,producer):
 ns={"P":Path,"json":json,"os":os}
 exec(compile(function(p,"put"),"original-put-only","exec"),ns)
 putters.append(ns["put"])
input_root=D/"private-additional-control-inputs-r1"
assert not input_root.exists()
input_root.mkdir()
counter=0
def emitted(value,compact=True,version=1):
 global counter
 counter+=1;p=input_root/(str(counter)+".json")
 putters[version](p,value,compact=compact)
 return p.read_bytes()
def value(path,raw):
 ns,_=n["context"](path,{str(n["PHASE"]/"receipt.json"):raw})
 body=n["function_body"](path)
 prefix=body[body.index("\n")+1:body.index('    assert v["schema"]')]
 exec(compile("def decode_only():\n"+prefix+"    return v\n","original-decode-prefix","exec"),ns)
 return ns["decode_only"]()
def canonical(v):
 return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()).hexdigest()
vectors=next(x for x in ast.parse(cs).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="negative" for t in x.targets))
exec(compile(ast.Module(body=[vectors],type_ignores=[]),"original11negative-vectors","exec"),n)
native=json.loads(n["checked"](n["NATIVE"]));lease=json.loads(n["checked"](n["LEASE"]))
negative=[]
for label,keypath,newvalue,target in n["negative"]:
 obj=copy.deepcopy(native if target=="receipt" else lease);cursor=obj
 for key in keypath[:-1]:cursor=cursor[key]
 cursor[keypath[-1]]=newvalue
 raw=emitted(obj)
 remote=str(n["PHASE"]/"receipt.json" if target=="receipt" else n["INNER"])
 outcomes=[n["reject"](p,{remote:raw}) for p in paths]
 assert outcomes==["AssertionError","AssertionError"],(label,outcomes)
 negative.append({"label":label,"actualFramedBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),"outcomes":outcomes})
 del obj,cursor,raw
positive=[]
values=[
 ("empty-object",{}),
 ("escaped-member-keys-and-nested-values",{"quote\"colon:newline\n":"עברית 😀\\","other":[{"brace":"},[\\\""},[None,True,False,3,-0.0,{"x":"\ud800"}]]}),
 ("repeated-root-strings",{"items":["root-repeat-value"]*30}),
 ("independent-containers",{"left":{"a":["same",["same"]]},"right":{"a":["same",["same"]]}}),
 ("entry-limit",{"items":["unique-"+str(i) for i in range(9000)],"repeat":["same"]*100}),
 ("byte-limit",{"items":[str(i)+"-"+"x"*128 for i in range(5000)],"repeat":["same"]*100}),
 ("numeric-constant-types",{"negativeZero":-0.0,"zero":0,"bool":True,"none":None,"nan":float("nan"),"positive":float("inf"),"negative":float("-inf")})
]
for label,obj in values:
 raw=emitted(obj);v=[value(p,raw) for p in paths]
 assert canonical(v[0])==canonical(v[1])==canonical(json.loads(raw))
 if label=="repeated-root-strings":
  assert all(x["items"][0] is x["items"][1] for x in v)
 if label=="independent-containers":
  for x in v:
   x["left"]["a"].append("left-only")
   x["left"]["a"][1].append("nested-left-only")
   assert x["right"]["a"]==["same",["same"]]
 positive.append({"label":label,"rawBytes":len(raw),"fullValueEquivalent":True,"originalRootStringSharingAndIndependentContainersPreserved":True})
 del raw,v
valid_profiles=[
 ("duplicate-top-key-discard",b'{  \n"drop":"'+b"x"*(600*1024)+b'",\n"drop":"kept",\n"again":"kept"\n}\n'),
 ("valid-fallback-whitespace",b'{  \n"a" : [1,2],\n"b":{"x":3}\n}\n'),
 ("valid-fallback-multiline-value",b'{  \n"a":[\n1,2\n]\n}\n'),
 ("valid-fallback-no-terminal-newline",b'{  \n"a":1\n}'),
]

# Nested framing controls exercise new state transitions against the unchanged
# complete standard decoder, including duplicate and legacy fallback semantics.
valid_profiles.extend([
 ("nested-empty-containers",b'{  \n"root":{\n"array":[],\n"object":{}\n}\n}\n'),
 ("nested-duplicate-object",b'{  \n"root":{\n"dup":{\n"old":1\n},\n"dup":{\n"new":2\n}\n}\n}\n'),
 ("nested-duplicate-array",b'{  \n"root":{\n"dup":[\n1,\n2\n],\n"dup":[\n3\n]\n}\n}\n'),
 ("nested-array-of-objects",b'{  \n"root":[\n{\n"k":"same"\n},\n{\n"k":"same"\n}\n]\n}\n'),
 ("mixed-inline-and-framed",b'{  \n"root":[\n{"k":[1,2]},\n[true,null],\n{\n"k":3\n}\n]\n}\n'),
 ("duplicate-root-container",b'{  \n"root":[\n1\n],\n"root":{\n"k":2\n}\n}\n'),
 ("non-ascii-framing-fallback",'{  \n"עברית":{\n"טקסט":"שלום 😀"\n}\n}\n'.encode("utf-8")),
])
deep={"kept":"original"}
for _ in range(132):deep={"level":deep}
valid_profiles.append(("deep-framing-original-decoder-fallback",emitted(deep)))

for label,raw in valid_profiles:
 v=[value(p,raw) for p in paths]
 assert canonical(v[0])==canonical(v[1])==canonical(json.loads(raw)),label
 positive.append({"label":label,"rawBytes":len(raw),"fullValueEquivalent":True})
 del v
malformed=[
 ("missing-comma",b'{  \n"a":1\n"b":2\n}\n'),
 ("trailing-comma",b'{  \n"a":1,\n}\n'),
 ("truncated-member",b'{  \n"a":[1,\n}\n'),
 ("trailing-bytes",b'{  \n"a":1\n}\nx'),
 ("invalid-key",b'{  \na:1\n}\n'),
 ("invalid-ascii",b'{  \n"a":"\xff"\n}\n'),
 ("truncated-closing",b'{  \n"a":1\n')
]

malformed.extend([
 ("nested-object-missing-comma",b'{  \n"root":{\n"a":1\n"b":2\n}\n}\n'),
 ("nested-array-missing-comma",b'{  \n"root":[\n1\n2\n]\n}\n'),
 ("nested-object-trailing-comma",b'{  \n"root":{\n"a":1,\n}\n}\n'),
 ("nested-array-trailing-comma",b'{  \n"root":[\n1,\n]\n}\n'),
 ("nested-object-wrong-close",b'{  \n"root":{\n"a":1\n]\n}\n'),
 ("nested-array-wrong-close",b'{  \n"root":[\n1\n}\n}\n'),
 ("closed-child-missing-parent-comma",b'{  \n"root":[\n1\n]\n"next":2\n}\n'),
 ("extra-root-container",b'{  \n"root":{\n"a":1\n}\n}\n{}\n'),
])

refusals=[]
for label,raw in malformed:
 outcomes=[n["encoding_control"](p,raw) for p in paths]
 assert outcomes[0]==outcomes[1] and outcomes[0]["result"]!="ACCEPTED",(label,outcomes)
 refusals.append({"label":label,"outcomes":outcomes})
class FaultFile:
 def __init__(self,physical,handle,kind):
  self.physical=physical;self.handle=handle;self.kind=kind;self.done=False
 def __enter__(self):return self
 def __exit__(self,*args):self.handle.close()
 def fileno(self):return self.handle.fileno()
 def mutate(self):
  if self.done:return
  self.done=True
  if self.kind=="grow":
   with self.physical.open("ab") as f:f.write(b" ")
  elif self.kind=="truncate":
   with self.physical.open("r+b") as f:f.truncate(self.physical.stat().st_size-1)
  elif self.kind=="replace":
   raw=self.physical.read_bytes()
   self.physical.rename(self.physical.with_name(self.physical.name+".retained"))
   with self.physical.open("xb") as f:f.write(raw)
   os.chown(self.physical,501,-1)
 def read(self,*args):
  x=self.handle.read(*args);self.mutate();return x
 def readline(self,*args):
  x=self.handle.readline(*args);self.mutate();return x
 def readinto(self,*args):
  x=self.handle.readinto(*args);self.mutate();return x
class FaultPhase(n["LogicalPhase"]):
 def __init__(self,logical,physical,kind):
  super().__init__(logical,physical);self.kind=kind
 def __truediv__(self,name):
  return FaultPhase(self.logical/name,self.physical/name,self.kind)
 def open(self,*args,**kwargs):
  return FaultFile(self.physical,self.physical.open(*args,**kwargs),self.kind)
identity=[]
for kind in ("grow","truncate","replace","symlink"):
 outcomes=[]
 for index,p in enumerate(paths):
  root=input_root/("fault-"+kind+"-"+str(index));root.mkdir()
  local=root/"receipt.json";raw=n["checked"](n["NATIVE"])
  with local.open("xb") as f:f.write(raw)
  os.chown(local,501,-1)
  if kind=="symlink":
   local.rename(root/"receipt.retained")
   local.symlink_to("receipt.retained")
  ns,_=n["context"](p)
  ns["PHASE"]=FaultPhase(n["PHASE"],root,kind)
  try:ns["reconcile"]();outcome="ACCEPTED"
  except (AssertionError,ValueError,KeyError,UnicodeDecodeError) as e:outcome=type(e).__name__
  outcomes.append(outcome)
 assert outcomes==["AssertionError","AssertionError"],(kind,outcomes)
 identity.append({"label":kind,"outcomes":outcomes,"actualPrivateFileMutation":True,"originalInputsUnmodified":True})
defaults=[]
for label,obj in (("actual-native-receipt",native),("actual-original-lease",lease),("unicode-nesting",{"שלום":["😀",{"x":"\ud800","flag":True}]})):
 old=emitted(obj,compact=False,version=0);new=emitted(obj,compact=False,version=1)
 assert old==new
 defaults.append({"label":label,"bytes":len(new),"sha256":hashlib.sha256(new).hexdigest(),"defaultBytesUnchanged":True})
for label,obj in (("array",[{"שלום":"😀"},1,None]),("null",None),("boolean",True),("number",-0.0)):
 old=emitted(obj,compact=True,version=0);new=emitted(obj,compact=True,version=1)
 assert old==new
 defaults.append({"label":"compact-nonobject-"+label,"bytes":len(new),"defaultBytesUnchanged":True})
for p,d in n["BOUND"].items():assert hashlib.sha256(Path(p).read_bytes()).hexdigest()==d
result={"schema":"pinkha-root-framed-receipt-complete-additional-gcp-controls/1","atUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"status":"PASS","sourceSupervisorSHA256":"9ba38ed68b790d56149d214a639f562db46e68371035a2f66066f432dfe74ab6","sourceProducerSHA256":"f470e41c124a15e8a4df6d5ee010b4034ad665615b9d6e13d3196048948a107f","sameOriginal11ValidationControlsOnFramedInputs":negative,"completeFramedValuesAndFallbackProfiles":positive,"malformedProfilesRefused":refusals,"actualFileIdentityFailureControls":identity,"producerCompatibility":defaults,"originalInputsUnchanged":True,"originalContainersRemainIndependent":True,"originalRootStringSharingPreserved":True,"wholeSupervisor24MiBUnchanged":True,"MacMemoryGate":"NOT_RUN","macActions":0,"nativeActions":0,"fullProducerAndSupervisorModulesNeverExecuted":True}
raw=(json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode();out=D/"actual-nested-framed-receipt-additional-gcp-controls-r5-r1.json"
with out.open("xb") as f:f.write(raw)
print(json.dumps({"path":str(out),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"counts":{"framedNegatives":len(negative),"positiveProfiles":len(positive),"malformed":len(refusals),"identityFaultPairs":len(identity),"producerCompatibility":len(defaults)},"status":"PASS","MacGate":"NOT_RUN"}))
