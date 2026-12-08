import os,sys,stat,json,hashlib,pathlib,subprocess,signal,time,errno,types,datetime,ast,traceback
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/core40-baseline-r3-failure-repair-r1")
P=pathlib.Path
sha=lambda b:hashlib.sha256(b).hexdigest()
original=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/core40-resolver-module-lock-fix-root-r1/allocated_owned_bytes.module-lock-r2.py").read_bytes()
candidate=(D/"allocated_owned_bytes.pcm-tmp-r1.py").read_bytes()
assert sha(candidate)=="a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d"
full=(D/"baseline-controller-source-only-prototype-r1.py").read_bytes()
lines=full.decode().splitlines(True);defs={n.name:"".join(lines[n.lineno-1:n.end_lineno])for n in ast.parse(full).body if isinstance(n,ast.FunctionDef)}
assert defs["allocated_owned_bytes"].encode()==candidate
case_root=D/"pcm-tmp-boundary-probes-r1";case_root.mkdir(mode=0o700)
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
 {"name":"original-native-reproduces-observed-pcm-tmp-race","original":True,"expected":"FileNotFoundError"},
 {"name":"native-pcm-temporary-disappears","accepted":True},
 {"name":"native-pcm-temporary-renamed-permanent-content-counted","accepted":True,"rename":True},
 {"name":"native-pcm-temporary-reappears-counted","accepted":True,"refill":True},
 {"name":"resolver-phase-cannot-forgive-derived-pcm-temporary","label":"original-resolve","expected":"FileNotFoundError"},
 {"name":"immutable-source-pcm-temporary-is-strict","path":"source/Module/ObjectiveC-1G8H182PQX3QE-035daf0a.pcm.tmp","expected":"FileNotFoundError"},
 {"name":"immutable-control-input-is-strict","control":True,"path":"inputs/ObjectiveC-1G8H182PQX3QE-035daf0a.pcm.tmp","expected":"FileNotFoundError"},
 {"name":"permanent-derived-module-content-is-strict","path":"cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/ObjectiveC-1G8H182PQX3QE.pcm","expected":"FileNotFoundError"},
 {"name":"unrelated-swift-module-temporary-is-strict","path":"cache/swift-modules/RG1VYQVYZSI/ObjectiveC-1G8H182PQX3QE-035daf0a.pcm.tmp","expected":"FileNotFoundError"},
 {"name":"other-temp-file-suffix-is-strict","path":"cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/ObjectiveC-035daf0a.o.tmp","expected":"FileNotFoundError"},
 {"name":"lowercase-module-key-is-strict","path":"cache/derived-data/ModuleCache.noindex/lowercase/ObjectiveC-035daf0a.pcm.tmp","expected":"FileNotFoundError"},
 {"name":"deeper-module-shape-is-strict","path":"cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/deeper/ObjectiveC-035daf0a.pcm.tmp","expected":"FileNotFoundError"},
 {"name":"no-live-child-remains-strict","nochild":True,"expected":"FileNotFoundError"},
 {"name":"retired-popen-remains-strict","retired":True,"expected":"FileNotFoundError"},
 {"name":"actually-exited-popen-remains-strict","closed":True,"expected":"FileNotFoundError"},
 {"name":"finalizing-remains-strict","finalizing":True,"expected":"FileNotFoundError"},
 {"name":"native-not-dispatched-remains-strict","nativeDispatched":False,"expected":"FileNotFoundError"},
 {"name":"two-live-children-remain-strict","two":True,"expected":"FileNotFoundError"},
 {"name":"schemes-command-remains-strict","label":"original-schemes","expected":"FileNotFoundError"},
 {"name":"destinations-command-remains-strict","label":"original-destinations","expected":"FileNotFoundError"},
 {"name":"wrong-owner-record-rejected","wrongOwner":True,"expected":"AssertionError"},
 {"name":"wrong-owned-ancestor-rejected","wrongAncestor":True,"expected":"AssertionError"},
 {"name":"permission-error-is-not-forgiven","permission":True,"expected":"PermissionError"},
 {"name":"finite-256-race-bound-retained","fullRaces":True,"expected":"AssertionError"},
 {"name":"missing-live-root-rejected","missingRoot":True,"expected":"AssertionError"},
 {"name":"aliased-control-root-rejected","controlRootAlias":True,"expected":"AssertionError"},
 {"name":"aliased-work-root-rejected","workRootAlias":True,"expected":"AssertionError"},
 {"name":"aliased-temporary-ancestor-rejected","aliasAncestor":True,"expected":"AssertionError"},
 {"name":"temporary-symlink-revival-rejected","refillSymlink":True,"expected":"AssertionError"},
 {"name":"temporary-directory-revival-rejected","refillDirectory":True,"expected":"AssertionError"},
 {"name":"temporary-fifo-revival-rejected","refillFIFO":True,"expected":"AssertionError"},
 {"name":"existing-native-swift-module-lock-scope-retained","path":"cache/swift-modules/N48ZP3I2LNUD/Foundation-24LYWIP48SHNP.pcm.lock","accepted":True,"expectedScope":"swift-module-lock"},
 {"name":"existing-resolver-swift-module-lock-scope-retained","label":"original-resolve","path":"cache/swift-modules/N48ZP3I2LNUD/Foundation-24LYWIP48SHNP.pcm.lock","accepted":True,"expectedScope":"swift-module-lock"},
 {"name":"existing-native-build-intermediate-scope-retained","path":"cache/derived-data/Build/Intermediates.noindex/Module/temp.o","accepted":True,"expectedScope":"build-intermediate"},
 {"name":"bounded-module-name-stays-strict","path":"cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/"+"M"*225+".pcm.tmp","expected":"FileNotFoundError"},
 {"name":"bounded-module-key-stays-strict","path":"cache/derived-data/ModuleCache.noindex/"+"R"*65+"/ObjectiveC-035daf0a.pcm.tmp","expected":"FileNotFoundError"}
]
initial_path_lstat=P.lstat
try:
 live=parked("retained-live-control-child");second=parked("second-live-control-child");exited=parked("retained-exited-control-child",done=True)
 for index,c in enumerate(C):
  remaining()
  root=case_root/("%02d-%s"%(index+1,c["name"]));work=root/"work";control=root/"control";work.mkdir(parents=True);control.mkdir()
  owner={"agent_id":"agent-e5f3e53795564c35a8d9e0db3f7368b4","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","attempt":"control-probe-not-native","source":"b766e38a3f84b359d59e992eb513fbce54ee0e54"}
  own=work/".anytypecore-cohort40-owner.json";bad=dict(owner)
  if c.get("wrongOwner"):bad["agent_id"]="distinct-fixture-owner"
  owner_write(own,json.dumps(bad).encode())
  relative=c.get("path","cache/derived-data/ModuleCache.noindex/RG1VYQVYZSI/ObjectiveC-1G8H182PQX3QE-035daf0a.pcm.tmp")
  target=(control if c.get("control")else work)/relative
  owner_write(target,b"original-pcm-temporary-fixture\n")
  own_dirs(root)
  if c.get("wrongAncestor"):os.chown(target.parent,0,-1)
  if c.get("missingRoot"):control.rmdir()
  if c.get("controlRootAlias"):
   moved=root/"actual-control";control.rename(moved);control.symlink_to(moved,target_is_directory=True)
  if c.get("workRootAlias"):
   moved=root/"actual-work";work.rename(moved);work.symlink_to(moved,target_is_directory=True)
  label=c.get("label","original-native40");child=exited if c.get("closed")else live
  held=[] if c.get("nochild")else[(label,child)]
  if c.get("two"):held.append(("original-native40",second))
  result={"nativeDispatched":c.get("nativeDispatched",label=="original-native40"),"resolveDispatched":c.get("resolveDispatched",label=="original-resolve")}
  if "resolveExit"in c:result["resolveExit"]=c["resolveExit"]
  if c.get("fullRaces"):result["generatedCacheBudgetRaces"]=[{"priorProbeEvent":i}for i in range(256)]
  state={"interleaved":False,"refilled":False,"permissionRaised":False,"renamedTo":None,"ancestorAliased":False}
  def walk(base,followlinks=False):
   for directory,ds,fs in os.walk(base,followlinks=followlinks):
    if P(directory)==target.parent and target.name in fs and not state["interleaved"]:
     state["interleaved"]=True
     if not c.get("permission"):
      if c.get("rename"):
       renamed=target.with_suffix("");target.rename(renamed);state["renamedTo"]=str(renamed)
      else:target.unlink()
      if c.get("aliasAncestor"):
       moved=target.parent.with_name(target.parent.name+"-actual");target.parent.rename(moved);target.parent.symlink_to(moved,target_is_directory=True);state["ancestorAliased"]=True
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
   if P(path)==own and any(c.get(key)for key in ("refill","refillSymlink","refillDirectory","refillFIFO"))and not state["refilled"]:
    if c.get("refillSymlink"):
     anchor=work/"immutable-fixture.swift";owner_write(anchor,b"protected fixture content\n");target.symlink_to(anchor);os.lchown(target,501,-1)
    elif c.get("refillDirectory"):target.mkdir();os.chown(target,501,-1)
    elif c.get("refillFIFO"):os.mkfifo(target,0o644);os.chown(target,501,-1)
    else:owner_write(target,b"replacement-accounted-blocks\n"*2048)
    state["refilled"]=True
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
  assert state["interleaved"]or c.get("missingRoot")or c.get("controlRootAlias")or c.get("workRootAlias"),c["name"]
  if c.get("accepted"):
   assert error is None,(c["name"],error)
   current=exact_blocks([control,work]);sampling=result["allocatedOwnedSampling"];races=result["generatedCacheBudgetRaces"]
   assert len(races)==1 and len(sampling["samples"])==2
   assert sample==max(x["allocatedBytes"]for x in sampling["samples"])and sample>=current
   assert sampling["atomicSnapshot"]is False and sampling["inspectedNodes"]<=150000
   assert races[0]["childLabel"]==label
   assert races[0]["generatedScope"]==c.get("expectedScope","derived-module-pcm-temporary")
   assert races[0]["missingOnImmediateReread"]is (not c.get("refill",False))
   if c.get("refill"):assert target.read_bytes()==b"replacement-accounted-blocks\n"*2048 and target.stat().st_blocks>0
   if c.get("rename"):assert not target.exists() and P(state["renamedTo"]).read_bytes()==b"original-pcm-temporary-fixture\n" and P(state["renamedTo"]).stat().st_blocks>0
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
report={"schema":"pinkha.original-pcm-temporary-budget-controlled-filesystem-probes/1","atUTC":now(),"source":{"functionSHA256":sha(candidate),"originalFunctionSHA256":sha(original),"prototypeSHA256":sha(full)},"testCount":len(rows),"passed":len(rows),"failed":0,"observations":rows,"actualOwnedGCPProcessClosure":closure,"limits":{"ownProbeDeadlineSeconds":45,"noNative":True,"productionNativeNodeBoundUnchanged":150000,"productionRaceBoundUnchanged":256},"method":"Exact frozen original helper/function bodies, real isolated UID501 filesystem entries and actual retained Python Popen objects. Deterministic os.walk interleave removes or renames real PCM temporary files; regular/symlink/directory/FIFO revivals and root/ancestor aliases are real isolated filesystem entries. One lstat permission error is explicitly injected. Runtime phase labels are modeled. This proves control boundaries only and gives zero Swift/XCTest/App credit.","originalFixturesOrControllerMutated":False,"MacActions":0,"runtimeProductAcceptance":False}
out=D/"pcm-tmp-boundary-probes-r1.json";raw=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
with out.open("xb")as f:f.write(raw)
print(json.dumps({"path":str(out),"bytes":len(raw),"sha256":sha(raw),"controls":len(rows),"passed":len(rows),"ownedProcesses":closure,"swiftTests":0,"nativeRuns":0}))
