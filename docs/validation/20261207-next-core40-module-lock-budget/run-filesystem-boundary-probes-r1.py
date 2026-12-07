import os,sys,stat,json,hashlib,pathlib,subprocess,signal,time,errno,types,datetime,ast,traceback
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/core40-resolver-module-lock-fix-root-r1")
P=pathlib.Path
sha=lambda b:hashlib.sha256(b).hexdigest()
original=(D/"allocated_owned_bytes.original.py").read_bytes()
candidate=(D/"allocated_owned_bytes.module-lock-r2.py").read_bytes()
assert sha(candidate)=="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
full=(D/"baseline-controller-source-only-prototype-r2.py").read_bytes()
lines=full.decode().splitlines(True);defs={n.name:"".join(lines[n.lineno-1:n.end_lineno])for n in ast.parse(full).body if isinstance(n,ast.FunctionDef)}
assert defs["allocated_owned_bytes"].encode()==candidate
case_root=D/"filesystem-boundary-probes-r1";case_root.mkdir(mode=0o700)
deadline=time.monotonic()+45
children_owned=[];streams=[];closure=[];rows=[]
def remaining(*_):
 assert time.monotonic()<deadline,"Probe deadline"
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def owner_write(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 path.write_bytes(data);path.chmod(0o644);os.chown(path,501,-1)
def own_dirs(root):
 for directory,ds,fs in os.walk(root):
  os.chown(directory,501,-1)
  for name in ds:os.chown(P(directory)/name,501,-1)
  for name in fs:os.chown(P(directory)/name,501,-1)
def parked(label,done=False):
 out=(case_root/(label+".stdout")).open("xb");err=(case_root/(label+".stderr")).open("xb");streams.extend([out,err])
 proc=subprocess.Popen([sys.executable,"-c","import sys; sys.stdin.buffer.read()" if not done else "pass"],stdin=subprocess.PIPE,stdout=out,stderr=err,start_new_session=True)
 children_owned.append((label,proc))
 if done:proc.communicate(timeout=5)
 return proc
def exact_blocks(roots):
 total=0;seen=set()
 for root in roots:
  if not os.path.lexists(root):continue
  for directory,ds,fs in os.walk(root,followlinks=False):
   nodes=[P(directory),*[P(directory)/n for n in fs],*[P(directory)/n for n in ds if(P(directory)/n).is_symlink()]]
   for p in nodes:
    st=p.lstat();key=(st.st_dev,st.st_ino)
    if key not in seen:seen.add(key);total+=st.st_blocks*512
 return total
C=[
 {"name":"original-resolver-reproduces-observed-lock-race","original":True,"expected":"FileNotFoundError"},
 {"name":"resolver-lock-disappears","accepted":True},
 {"name":"resolver-lock-reappears-counted","accepted":True,"refill":True},
 {"name":"native-lock-disappears","label":"original-native40","accepted":True},
 {"name":"native-lock-reappears-counted","label":"original-native40","accepted":True,"refill":True},
 {"name":"native-original-intermediate-path-retained","label":"original-native40","path":"cache/derived-data/Build/Intermediates.noindex/Module/temp.o","accepted":True},
 {"name":"native-original-intermediate-refill-counted","label":"original-native40","path":"cache/derived-data/Build/Intermediates.noindex/Module/temp.o","accepted":True,"refill":True},
 {"name":"immutable-source-unchanged-strictness","path":"source/Module/Foundation.pcm.lock","expected":"FileNotFoundError"},
 {"name":"immutable-control-input-strict","control":True,"path":"inputs/Foundation.pcm.lock","expected":"FileNotFoundError"},
 {"name":"module-content-is-not-a-lock","path":"cache/swift-modules/N48ZP3I2LNUD/Foundation-24LYWIP48SHNP.pcm","expected":"FileNotFoundError"},
 {"name":"unrecognized-module-key-is-strict","path":"cache/swift-modules/lowercase/Foundation-24LYWIP48SHNP.pcm.lock","expected":"FileNotFoundError"},
 {"name":"deeper-module-cache-shape-is-strict","path":"cache/swift-modules/N48ZP3I2LNUD/deeper/Foundation-24LYWIP48SHNP.pcm.lock","expected":"FileNotFoundError"},
 {"name":"schemes-command-remains-strict","label":"original-schemes","expected":"FileNotFoundError"},
 {"name":"destinations-command-remains-strict","label":"original-destinations","expected":"FileNotFoundError"},
 {"name":"no-live-child-remains-strict","nochild":True,"expected":"FileNotFoundError"},
 {"name":"retired-popen-remains-strict","retired":True,"expected":"FileNotFoundError"},
 {"name":"actually-exited-popen-remains-strict","closed":True,"expected":"FileNotFoundError"},
 {"name":"finalizing-remains-strict","finalizing":True,"expected":"FileNotFoundError"},
 {"name":"resolver-not-dispatched-remains-strict","resolveDispatched":False,"expected":"FileNotFoundError"},
 {"name":"resolver-with-observed-exit-remains-strict","resolveExit":0,"expected":"FileNotFoundError"},
 {"name":"native-not-dispatched-remains-strict","label":"original-native40","nativeDispatched":False,"expected":"FileNotFoundError"},
 {"name":"two-live-children-remain-strict","two":True,"expected":"FileNotFoundError"},
 {"name":"wrong-owner-record-rejected","wrongOwner":True,"expected":"AssertionError"},
 {"name":"wrong-owned-ancestor-rejected","wrongAncestor":True,"expected":"AssertionError"},
 {"name":"permission-error-is-not-forgiven","permission":True,"expected":"PermissionError"},
 {"name":"finite-256-race-bound-retained","fullRaces":True,"expected":"AssertionError"},
 {"name":"missing-live-root-is-rejected","missingRoot":True,"expected":"AssertionError"}
]
initial_path_lstat=P.lstat
try:
 live=parked("retained-live-control-child");second=parked("second-live-control-child");exited=parked("retained-exited-control-child",done=True)
 for index,c in enumerate(C):
  remaining()
  root=case_root/("%02d-%s"%(index+1,c["name"]));work=root/"work";control=root/"control";work.mkdir(parents=True);control.mkdir()
  owner={"agent_id":"agent-3f0aa566e5f5467cb3a39b8f30884658","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","attempt":"control-probe-not-native","source":"b766e38a3f84b359d59e992eb513fbce54ee0e54"}
  own=work/".anytypecore-cohort40-owner.json";bad=dict(owner)
  if c.get("wrongOwner"):bad["agent_id"]="distinct-fixture-owner"
  owner_write(own,json.dumps(bad).encode())
  relative=c.get("path","cache/swift-modules/N48ZP3I2LNUD/Foundation-24LYWIP48SHNP.pcm.lock")
  target=(control if c.get("control")else work)/relative
  owner_write(target,b"original-lock-fixture\n")
  own_dirs(root)
  if c.get("wrongAncestor"):os.chown(target.parent,0,-1)
  if c.get("missingRoot"):control.rmdir()
  label=c.get("label","original-resolve");child=exited if c.get("closed")else live
  held=[] if c.get("nochild")else[(label,child)]
  if c.get("two"):held.append(("original-native40",second))
  result={"nativeDispatched":c.get("nativeDispatched",label=="original-native40"),"resolveDispatched":c.get("resolveDispatched",label=="original-resolve")}
  if "resolveExit"in c:result["resolveExit"]=c["resolveExit"]
  if c.get("fullRaces"):result["generatedCacheBudgetRaces"]=[{"priorProbeEvent":i}for i in range(256)]
  state={"interleaved":False,"refilled":False,"permissionRaised":False}
  def walk(base,followlinks=False):
   for directory,ds,fs in os.walk(base,followlinks=followlinks):
    if P(directory)==target.parent and target.name in fs and not state["interleaved"]:
     state["interleaved"]=True
     if not c.get("permission"):target.unlink()
    yield directory,ds,fs
  def path_lstat(self,*args,**kwargs):
   if c.get("permission")and self==target and state["interleaved"]and not state["permissionRaised"]:
    state["permissionRaised"]=True
    raise PermissionError(errno.EACCES,"Injected lstat permission boundary",str(self))
   return initial_path_lstat(self,*args,**kwargs)
  g={"P":P,"WORK":work,"control":control,"os":types.SimpleNamespace(path=os.path,walk=walk),"stat":stat,"re":__import__("re"),"json":json,"MIB":1024**2,"children":held,"retired_popen_identities":{id(child)}if c.get("retired")else set(),"finalizing":c.get("finalizing",False),"r":result,"remaining":remaining,"now":now,"AGENT":owner["agent_id"],"CONVERSATION":owner["conversation_id"],"spec":{"attempt":owner["attempt"],"source":owner["source"]}}
  exec(compile(defs["stable_identity"]+defs["regular"],"exact-original-input-helpers","exec"),g)
  genuine_regular=g["regular"]
  def regular(path,*args,**kwargs):
   value=genuine_regular(path,*args,**kwargs)
   if P(path)==own and c.get("refill")and not state["refilled"]:
    owner_write(target,b"replacement-accounted-blocks\n"*2048);state["refilled"]=True
   return value
  g["regular"]=regular
  body=original if c.get("original")else candidate
  exec(compile(body,"exact-frozen-budget-function","exec"),g)
  error=None;sample=None
  try:
   P.lstat=path_lstat
   sample=g["allocated_owned_bytes"]()
  except BaseException as e:
   error={"type":type(e).__name__,"message":str(e)}
  finally:P.lstat=initial_path_lstat
  assert state["interleaved"]or c.get("missingRoot"),c["name"]
  if c.get("accepted"):
   assert error is None,(c["name"],error)
   current=exact_blocks([control,work]);sampling=result["allocatedOwnedSampling"];races=result["generatedCacheBudgetRaces"]
   assert len(races)==1 and len(sampling["samples"])==2
   assert sample==max(x["allocatedBytes"]for x in sampling["samples"])and sample>=current
   assert sampling["atomicSnapshot"]is False and sampling["inspectedNodes"]<=150000
   assert races[0]["childLabel"]==label
   assert races[0]["missingOnImmediateReread"]is (not c.get("refill",False))
   if c.get("refill"):assert target.read_bytes()==b"replacement-accounted-blocks\n"*2048 and target.stat().st_blocks>0
  else:
   assert error and error["type"]==c["expected"],(c["name"],error,c["expected"])
   current=exact_blocks([control,work])
  rows.append({"name":c["name"],"result":"PASS_CONTROL_BOUNDARY","originalUnfixedNegativeControl":c.get("original",False),"expected":c.get("expected","bounded-live-sampling"),"actualError":error,"sample":sample,"currentActualFilesystemAllocatedBytes":current,"actualInterleave":state,"sampling":result.get("allocatedOwnedSampling"),"recordedRaces":len(result.get("generatedCacheBudgetRaces",[])),"scope":"GCP actual-filesystem+retained-Popen boundary probe; command label/phase modeled, no Xcode/Swift/native execution"})
finally:
 P.lstat=initial_path_lstat
 for label,p in children_owned:
  signals=[]
  if p.returncode is None:
   try:p.communicate(timeout=5)
   except subprocess.TimeoutExpired:
    os.killpg(p.pid,signal.SIGTERM);signals.append(int(signal.SIGTERM))
    try:p.wait(timeout=3)
    except subprocess.TimeoutExpired:
     os.killpg(p.pid,signal.SIGKILL);signals.append(int(signal.SIGKILL));p.wait(timeout=3)
  def absent(identity,group=False):
   try:os.killpg(identity,0)if group else os.kill(identity,0);return False
   except ProcessLookupError:return True
  closure.append({"label":label,"pid":p.pid,"pgid":p.pid,"exit":p.returncode,"parentReaped":p.returncode is not None,"pidAbsent":absent(p.pid),"groupAbsent":absent(p.pid,True),"signals":signals})
 for f in streams:f.close()
assert len(rows)==len(C)and all(x["pidAbsent"]and x["groupAbsent"]for x in closure)
report={"schema":"pinkha.original-module-lock-budget-controlled-filesystem-probes/1","atUTC":now(),"source":{"functionSHA256":sha(candidate),"originalFunctionSHA256":sha(original),"prototypeSHA256":sha(full)},"testCount":len(rows),"passed":len(rows),"failed":0,"observations":rows,"actualOwnedGCPProcessClosure":closure,"limits":{"ownProbeDeadlineSeconds":45,"noNative":True,"productionNativeNodeBoundUnchanged":150000,"productionRaceBoundUnchanged":256},"method":"Exact frozen original helper/function bodies, real isolated UID501 filesystem entries and actual retained Python Popen objects. Deterministic os.walk interleave removes real files; one lstat permission error explicitly injected. Runtime phase labels are modeled. This proves control boundaries only and gives zero Swift/XCTest/App credit.","originalFixturesOrControllerMutated":False,"MacActions":0,"runtimeProductAcceptance":False}
out=D/"filesystem-boundary-probes-r1.json";raw=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
with out.open("xb")as f:f.write(raw)
print(json.dumps({"path":str(out),"bytes":len(raw),"sha256":sha(raw),"controls":len(rows),"passed":len(rows),"ownedProcesses":closure,"swiftTests":0,"nativeRuns":0}))
