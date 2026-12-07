import pathlib,json,hashlib,stat,os,errno,time,datetime,types,ast,unittest.mock
B=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a")
K=B/"synchronized-dictionary-release-preclaim/native-controller-r2-volatile-build-budget"
D=B/"research-dictionary-active-budget-guard-probe-r1"
assert not os.path.lexists(D)
source=(K/"sampler-function.py").read_bytes()
assert len(source)==4602 and hashlib.sha256(source).hexdigest()=="c145fb5bdbfdec73ee9e1a97dff80871c4c6854aec78b57df098e09669642f06"
matches=[]
for p in K.iterdir():
 if p.suffix==".py":
  raw=p.read_bytes()
  if hashlib.sha256(raw).hexdigest()=="c9aeb1ef476390f1dd06577ef9f324215d65fff3d05cbda524d299d4cf43c1dc":matches.append((p,raw))
assert len(matches)==1
fullpath,fullraw=matches[0]
node=[n for n in ast.parse(fullraw).body if isinstance(n,ast.FunctionDef) and n.name=="allocated_owned_bytes"]
assert len(node)==1 and ast.get_source_segment(fullraw.decode(),node[0]).rstrip("\n")==source.decode().rstrip("\n")
D.mkdir(mode=0o755)
(D/"probe-source.py").write_bytes(pathlib.Path(__file__).read_bytes())
(D/"exact-sampler-function.py").write_bytes(source)
deadline=time.monotonic()+15
def remaining():
 assert time.monotonic()<deadline,"GCP guard probe hard local deadline"
def regular(p):
 st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
 raw=p.read_bytes();assert len(raw)==st.st_size
 return raw
results=[]
realwalk=os.walk
reallstat=pathlib.Path.lstat
for name,mode,expected in [
 ("live-generated-missing-then-replacement","replace","return"),
 ("live-immutable-source-missing","source","FileNotFoundError"),
 ("finalizing-generated-missing","finalizing","FileNotFoundError"),
 ("reaped-handle-generated-missing","reaped","FileNotFoundError"),
 ("live-generated-other-errno","errno","PermissionError"),
 ("live-two-sweeps-first-larger","decrease","return")]:
 remaining()
 case=D/name;case.mkdir()
 work=case/"WORK";control=case/"control";control.mkdir();work.mkdir()
 volatile=work/"cache/derived-data/Build/Intermediates.noindex";volatile.mkdir(parents=True)
 original=work/"original-source";original.mkdir()
 owner={"agent_id":"guard-probe-only-agent","conversation_id":"guard-probe-only-conversation","attempt":"gcp-guard-probe","source":"gcp-tiny-fixture-no-native"}
 (work/".synchronized-dictionary-owner.json").write_text(json.dumps(owner))
 generated=volatile/"generated.o.tmp";generated.write_bytes(b"a"*4096)
 sourcepath=original/"original.swift";sourcepath.write_text("original immutable test fixture\n")
 larger=volatile/"retained.o";larger.write_bytes(b"b"*65536)
 for p in [work,*[p for p in work.rglob("*") if p.is_dir()]]:os.chown(p,501,-1)
 for p in [p for p in work.rglob("*") if p.is_file()]:os.chown(p,501,-1)
 target=sourcepath if mode=="source" else generated
 child=types.SimpleNamespace(returncode=0 if mode=="reaped" else None)
 record={"nativeDispatched":True}
 namespace={"WORK":work,"control":control,"P":pathlib.Path,"children":[("original-native10",child)],
  "retired_popen_identities":set(),"finalizing":mode=="finalizing","r":record,"os":os,"stat":stat,
  "regular":regular,"json":json,"AGENT":owner["agent_id"],"CONVERSATION":owner["conversation_id"],
  "spec":owner,"remaining":remaining,"now":lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()}
 exec(compile(source.decode(),str(K/"sampler-function.py"),"exec"),namespace)
 state={"controlSweeps":0,"injected":False,"replacement":False,"errno":False}
 actions=[]
 def walk_hook(root,*args,**kwargs):
  if pathlib.Path(root)==control:
   state["controlSweeps"]+=1
   if state["controlSweeps"]==2:
    if mode=="replace":
     generated.write_bytes(b"replacement"*2048);os.chown(generated,501,-1);state["replacement"]=True
     actions.append({"operation":"create-genuine-tiny-replacement-before-second-walk","bytes":generated.stat().st_size})
    if mode=="decrease":
     larger.unlink()
     actions.append({"operation":"remove-own-larger-generated-node-before-second-walk"})
  for directory,ds,fs in realwalk(root,*args,**kwargs):
   if not state["injected"] and pathlib.Path(directory)==target.parent and target.name in fs:
    state["injected"]=True
    if mode=="errno":state["errno"]=True;actions.append({"operation":"inject-EACCES-on-enumerated-file-lstat"})
    else:
     prior=target.read_bytes();target.unlink()
     actions.append({"operation":"delete-own-file-after-actual-enumeration","path":str(target),"bytes":len(prior),"sha256":hashlib.sha256(prior).hexdigest()})
   yield directory,ds,fs
 def lstat_hook(p,*args,**kwargs):
  if state["errno"] and p==target:raise PermissionError(errno.EACCES,"explicit GCP guard probe",str(p))
  return reallstat(p,*args,**kwargs)
 observed=None;value=None
 try:
  with unittest.mock.patch.object(os,"walk",walk_hook),unittest.mock.patch.object(pathlib.Path,"lstat",lstat_hook):
   value=namespace["allocated_owned_bytes"]()
  observed="return"
 except BaseException as error:
  observed=type(error).__name__
  failure={"type":observed,"message":str(error),"errno":getattr(error,"errno",None)}
 else:failure=None
 row={"name":name,"expected":expected,"observed":observed,"returned":value,"actions":actions,"instrumentation":state,
  "record":record,"failure":failure,"sourceFunctionSHA256":hashlib.sha256(source).hexdigest(),
  "boundary":"GCP guard probe. Child is an explicitly modeled retained object, not a Popen/native process identity or native closure proof. Function bytes are unmodified; only new tiny fixture paths and enumeration/lstat timing are controlled."}
 results.append(row)
 (case/"result.json").write_text(json.dumps(row,sort_keys=True,indent=2)+"\n")
 assert observed==expected,row
 assert state["injected"],row
 if expected=="return":
  samples=record["allocatedOwnedSampling"]["samples"]
  assert len(samples)==2 and state["controlSweeps"]==2
  assert value==max(x["allocatedBytes"] for x in samples)
  assert len(record["generatedCacheBudgetRaces"])==1
  assert record["generatedCacheBudgetRaces"][0]["missingOnImmediateReread"] is True
  assert record["allocatedOwnedSampling"]["atomicSnapshot"] is False
  if mode=="replace":assert state["replacement"] and samples[1]["allocatedBytes"]>samples[0]["allocatedBytes"]
  if mode=="decrease":assert samples[0]["allocatedBytes"]>samples[1]["allocatedBytes"]
 else:assert not record["generatedCacheBudgetRaces"],row
proof={"schema":"research-source-only-dictionary-budget-guard-probe/1","at":datetime.datetime.now(datetime.timezone.utc).isoformat(),
 "source":{"path":str(K/"sampler-function.py"),"bytes":len(source),"sha256":hashlib.sha256(source).hexdigest()},
 "wholeChild":{"path":str(fullpath),"bytes":len(fullraw),"sha256":hashlib.sha256(fullraw).hexdigest()},
 "extractedFunctionExact":True,"cases":results,"passed":len(results),
 "productionSourceWrites":0,"MacOrNativeInvocation":False,"controllerMainExecuted":False,
 "ownerFixtureUID":501,"nativeHandleModelExplicit":True,"nodeAndDeadlineBoundsRemainOriginal":True,
 "qualification":"Only six GCP guard/fault-injection boundaries; no native test, actual child identity, compiler or complete controller acceptance.",
 "probeScript":{"bytes":(D/"probe-source.py").stat().st_size,"sha256":hashlib.sha256((D/"probe-source.py").read_bytes()).hexdigest()}}
raw=(json.dumps(proof,sort_keys=True,indent=2)+"\n").encode()
p=D/"source-boundary-probe-proof-r1.json";p.write_bytes(raw)
print(json.dumps({"path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"passed":len(results),"sourceOnly":True}))
