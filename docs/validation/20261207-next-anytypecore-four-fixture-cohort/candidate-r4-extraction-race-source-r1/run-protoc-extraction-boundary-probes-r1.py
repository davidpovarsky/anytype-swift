import os,sys,stat,json,hashlib,pathlib,subprocess,signal,time,errno,types,datetime,ast,traceback,shutil
D=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/core40-candidate-r4-extraction-race-source-r1")
P=pathlib.Path
sha=lambda b:hashlib.sha256(b).hexdigest()
original=pathlib.Path("/mnt/development/projects/evidence/pinkha-next-255b921a/core40-baseline-r3-failure-repair-r1/allocated_owned_bytes.pcm-tmp-r1.py").read_bytes()
assert sha(original)=="a909306ea8700ad258fe536a0330eb5b1384480ae9cc9264d8c6c2b002e40c8d"
candidate=(D/"allocated_owned_bytes.protoc-extraction-r2.py").read_bytes()
assert sha(candidate)=="e7844429694391b08945c7b30ca91c7a96ee506068a93c05e3ee4b08aececc86"
full=(D/"candidate-controller-source-only-prototype-r2.py").read_bytes()
assert sha(full)=="93bf9ddd8ba69d9a203e73c007660cd49352d75bada268654dca4822ae96f2bb"
lines=full.decode().splitlines(True);defs={n.name:"".join(lines[n.lineno-1:n.end_lineno])for n in ast.parse(full).body if isinstance(n,ast.FunctionDef)}
assert defs["allocated_owned_bytes"].encode()==candidate
case_root=D/"protoc-extraction-boundary-probes-r1";case_root.mkdir(mode=0o700)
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
 {"name":"original-resolver-file-reproduces-extraction-race","original":True,"expected":"FileNotFoundError"},
 {"name":"original-resolver-directory-reproduces-observed-extraction-race","original":True,"directory":True,"retireRoot":True,"expected":"FileNotFoundError"},
 {"name":"live-resolver-extraction-file-retired","accepted":True},
 {"name":"live-resolver-extraction-directory-retired","accepted":True,"directory":True},
 {"name":"live-resolver-entire-UUID-extraction-retired","accepted":True,"directory":True,"retireRoot":True},
 {"name":"live-resolver-UUID-moved-permanent-content-counted","accepted":True,"directory":True,"retireRoot":True,"rename":True},
 {"name":"live-resolver-extraction-file-reappears-counted","accepted":True,"refill":True},
 {"name":"live-resolver-extraction-directory-reappears-counted","accepted":True,"directory":True,"refill":True},
 {"name":"retired-directory-prunes-three-hundred-stale-siblings","accepted":True,"directory":True,"retireRoot":True,"manyFiles":True},
 {"name":"native-phase-cannot-forgive-resolver-extraction","label":"original-native40","expected":"FileNotFoundError"},
 {"name":"resolver-not-dispatched-is-strict","resolveDispatched":False,"expected":"FileNotFoundError"},
 {"name":"finished-resolve-is-strict","resolveExit":0,"expected":"FileNotFoundError"},
 {"name":"no-live-child-is-strict","nochild":True,"expected":"FileNotFoundError"},
 {"name":"retired-retained-process-is-strict","retired":True,"expected":"FileNotFoundError"},
 {"name":"actually-exited-retained-process-is-strict","closed":True,"expected":"FileNotFoundError"},
 {"name":"finalization-is-strict","finalizing":True,"expected":"FileNotFoundError"},
 {"name":"two-live-children-are-strict","two":True,"expected":"FileNotFoundError"},
 {"name":"scheme-discovery-phase-is-strict","label":"original-schemes","expected":"FileNotFoundError"},
 {"name":"malformed-extraction-UUID-is-strict","path":"cache/source-packages/artifacts/extract/swift-protobuf/protoc/not-a-UUID/protoc-32.1.artifactbundle/protoc-32.1-linux-aarch_64/include/google/descriptor.proto","expected":"FileNotFoundError"},
 {"name":"different-package-extraction-is-strict","path":"cache/source-packages/artifacts/extract/different-package/protoc/5EA3DC6E-DDDA-4940-BB8A-11BA04E55F72/protoc-32.1.artifactbundle/protoc-32.1-linux-aarch_64/include/google/descriptor.proto","expected":"FileNotFoundError"},
 {"name":"different-target-extraction-is-strict","path":"cache/source-packages/artifacts/extract/swift-protobuf/different-target/5EA3DC6E-DDDA-4940-BB8A-11BA04E55F72/protoc-32.1.artifactbundle/protoc-32.1-linux-aarch_64/include/google/descriptor.proto","expected":"FileNotFoundError"},
 {"name":"permanent-artifact-is-strict","path":"cache/source-packages/artifacts/swift-protobuf/protoc/5EA3DC6E-DDDA-4940-BB8A-11BA04E55F72/protoc-32.1.artifactbundle/protoc-32.1-linux-aarch_64/include/google/descriptor.proto","expected":"FileNotFoundError"},
 {"name":"dependency-checkout-is-strict","path":"cache/source-packages/checkouts/swift-protobuf/Sources/protected.swift","expected":"FileNotFoundError"},
 {"name":"original-source-is-strict","path":"source/Modules/AnytypeCore/protected.swift","expected":"FileNotFoundError"},
 {"name":"original-control-input-is-strict","control":True,"path":"inputs/protected.json","expected":"FileNotFoundError"},
 {"name":"different-owner-record-rejected","wrongOwner":True,"expected":"AssertionError"},
 {"name":"different-source-binding-rejected","wrongSource":True,"expected":"AssertionError"},
 {"name":"foreign-temporary-ancestor-rejected","wrongAncestor":True,"expected":"AssertionError"},
 {"name":"foreign-fixed-extraction-root-rejected","wrongFixedAncestor":True,"expected":"AssertionError"},
 {"name":"missing-fixed-extraction-root-is-strict","directory":True,"missingFixedRoot":True,"expected":"FileNotFoundError"},
 {"name":"aliased-temporary-ancestor-rejected","aliasAncestor":True,"expected":"AssertionError"},
 {"name":"permission-denial-is-not-forgiven","permission":True,"expected":"PermissionError"},
 {"name":"non-ENOENT-filesystem-error-is-not-forgiven","stale":True,"expected":"FileNotFoundError"},
 {"name":"finite-256-race-limit-is-retained","fullRaces":True,"expected":"AssertionError"},
 {"name":"symlink-revival-is-rejected","refillSymlink":True,"expected":"AssertionError"},
 {"name":"file-to-directory-revival-is-rejected","refillDirectory":True,"expected":"AssertionError"},
 {"name":"FIFO-revival-is-rejected","refillFIFO":True,"expected":"AssertionError"},
 {"name":"directory-to-file-revival-is-rejected","directory":True,"refillAsFile":True,"expected":"AssertionError"},
 {"name":"revived-file-with-foreign-owner-is-rejected","refill":True,"foreignRevival":True,"expected":"AssertionError"}
]
initial_path_lstat=P.lstat
try:
 live=parked("retained-live-control-child");second=parked("second-live-control-child");exited=parked("retained-exited-control-child",done=True)
 for index,c in enumerate(C):
  remaining()
  root=case_root/("%02d-%s"%(index+1,c["name"]));work=root/"work";control=root/"control";work.mkdir(parents=True);control.mkdir()
  owner={"agent_id":"agent-e5f3e53795564c35a8d9e0db3f7368b4","conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","attempt":"control-probe-not-native","source":"0af837576d9632f208adab56ce87892be64113cc"}
  own=work/".anytypecore-cohort40-owner.json";bad=dict(owner)
  if c.get("wrongOwner"):bad["agent_id"]="distinct-fixture-owner"
  if c.get("wrongSource"):bad["source"]="distinct-fixture-source"
  owner_write(own,json.dumps(bad).encode())
  relative=c.get("path","cache/source-packages/artifacts/extract/swift-protobuf/protoc/5EA3DC6E-DDDA-4940-BB8A-11BA04E55F72/protoc-32.1.artifactbundle/protoc-32.1-linux-aarch_64/include/google"+("" if c.get("directory") else "/descriptor.proto"))
  target=(control if c.get("control")else work)/relative
  if c.get("directory"):
   target.mkdir(parents=True)
   for k in range(300 if c.get("manyFiles") else 2):owner_write(target/("fixture-%03d.proto"%k),b"original-protoc-extraction-fixture\n")
  else:owner_write(target,b"original-protoc-extraction-fixture\n")
  own_dirs(root)
  fixed=work/"cache/source-packages/artifacts/extract/swift-protobuf/protoc"
  extraction=fixed/"5EA3DC6E-DDDA-4940-BB8A-11BA04E55F72"
  if c.get("wrongFixedAncestor"):os.chown(fixed,0,-1)
  if c.get("wrongAncestor"):os.chown(target.parent,0,-1)
  if c.get("missingRoot"):control.rmdir()
  if c.get("controlRootAlias"):
   moved=root/"actual-control";control.rename(moved);control.symlink_to(moved,target_is_directory=True)
  if c.get("workRootAlias"):
   moved=root/"actual-work";work.rename(moved);work.symlink_to(moved,target_is_directory=True)
  label=c.get("label","original-resolve");child=exited if c.get("closed")else live
  held=[] if c.get("nochild")else[(label,child)]
  if c.get("two"):held.append(("original-native40",second))
  result={"nativeDispatched":c.get("nativeDispatched",label=="original-native40"),"resolveDispatched":c.get("resolveDispatched",label=="original-resolve")}
  if "resolveExit"in c:result["resolveExit"]=c["resolveExit"]
  if c.get("fullRaces"):result["generatedCacheBudgetRaces"]=[{"priorProbeEvent":i}for i in range(256)]
  state={"interleaved":False,"refilled":False,"permissionRaised":False,"renamedTo":None,"ancestorAliased":False}
  def walk(base,followlinks=False):
   for directory,ds,fs in os.walk(base,followlinks=followlinks):
    trigger=(P(directory)==target if c.get("directory") else P(directory)==target.parent and target.name in fs)
    if trigger and not state["interleaved"]:
     state["interleaved"]=True
     if not c.get("permission") and not c.get("stale"):
      cut=fixed if c.get("missingFixedRoot") else extraction if c.get("retireRoot") else target
      assert cut.is_relative_to(work) or cut.is_relative_to(control)
      if c.get("rename"):
       moved=work/"cache/source-packages/artifacts/swift-protobuf/protoc/settled-artifact"
       moved.parent.mkdir(parents=True,exist_ok=True);own_dirs(root)
       cut.rename(moved);state["renamedTo"]=str(moved)
      elif cut.is_dir():shutil.rmtree(cut)
      else:cut.unlink()
      if c.get("aliasAncestor"):
       moved=target.parent.with_name(target.parent.name+"-actual");target.parent.rename(moved);target.parent.symlink_to(moved,target_is_directory=True);state["ancestorAliased"]=True
    yield directory,ds,fs
  def path_lstat(self,*args,**kwargs):
   if (c.get("permission") or c.get("stale"))and self==target and state["interleaved"]and not state["permissionRaised"]:
    state["permissionRaised"]=True
    if c.get("permission"):raise PermissionError(errno.EACCES,"Injected lstat permission boundary",str(self))
    raise FileNotFoundError(errno.ESTALE,"Injected non-ENOENT filesystem boundary",str(self))
   return initial_path_lstat(self,*args,**kwargs)
  g={"P":P,"WORK":work,"control":control,"os":types.SimpleNamespace(path=os.path,walk=walk),"stat":stat,"re":__import__("re"),"json":json,"MIB":1024**2,"children":held,"retired_popen_identities":{id(child)}if c.get("retired")else set(),"finalizing":c.get("finalizing",False),"r":result,"remaining":remaining,"now":now,"AGENT":owner["agent_id"],"CONVERSATION":owner["conversation_id"],"spec":{"attempt":owner["attempt"],"source":owner["source"]}}
  exec(compile(defs["stable_identity"]+defs["regular"],"exact-original-input-helpers","exec"),g)
  genuine_regular=g["regular"]
  def regular(path,*args,**kwargs):
   value=genuine_regular(path,*args,**kwargs)
   if P(path)==own and any(c.get(key)for key in ("refill","refillSymlink","refillDirectory","refillFIFO","refillAsFile"))and not state["refilled"]:
    target.parent.mkdir(parents=True,exist_ok=True)
    if c.get("refillSymlink"):
     anchor=work/"immutable-fixture.swift";owner_write(anchor,b"protected fixture content\n");target.symlink_to(anchor);os.lchown(target,501,-1)
    elif c.get("refillDirectory"):target.mkdir();os.chown(target,501,-1)
    elif c.get("refillFIFO"):os.mkfifo(target,0o644);os.chown(target,501,-1)
    elif c.get("directory") and not c.get("refillAsFile"):
     target.mkdir();owner_write(target/"returned.proto",b"replacement-accounted-blocks\n"*2048)
    else:owner_write(target,b"replacement-accounted-blocks\n"*2048)
    own_dirs(root)
    if c.get("foreignRevival"):os.chown(target,0,-1)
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
   assert races[0]["generatedScope"]==c.get("expectedScope","swiftpm-protoc-uuid-extraction")
   assert races[0]["missingOnImmediateReread"]is (not c.get("refill",False))
   if c.get("refill"):
    revived=target/"returned.proto" if c.get("directory") else target
    assert revived.read_bytes()==b"replacement-accounted-blocks\n"*2048 and revived.stat().st_blocks>0
   if c.get("rename"):
    relocated=list(P(state["renamedTo"]).rglob("*.proto"));assert not target.exists() and len(relocated)==2
    assert all(p.read_bytes()==b"original-protoc-extraction-fixture\n" and p.stat().st_blocks>0 for p in relocated)
   if c.get("directory") and not c.get("refill"):assert races[0]["prunedRetiredWalkDirectory"] is True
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
report={"schema":"pinkha.original-protoc-extraction-budget-controlled-filesystem-probes/1","atUTC":now(),"source":{"functionSHA256":sha(candidate),"originalFunctionSHA256":sha(original),"prototypeSHA256":sha(full)},"testCount":len(rows),"passed":len(rows),"failed":0,"observations":rows,"actualOwnedGCPProcessClosure":closure,"limits":{"ownProbeDeadlineSeconds":45,"noNative":True,"productionNativeNodeBoundUnchanged":150000,"productionRaceBoundUnchanged":256},"method":"Exact frozen original helper/function bodies, real isolated UID501 filesystem entries and actual retained Python Popen objects. Deterministic os.walk interleave removes or moves actual isolated SwiftPM-shaped UUID temporary files/directories after enumeration; current directory and300 stale siblings, permanent destination, revived regular/directory/symlink/FIFO types, foreign ownership and aliases are exercised. EACCES and ESTALE are explicitly injected. Existing36 PCM controls are retained evidence and are not rerun. Runtime phase labels are modeled. This proves control boundaries only and gives zero Swift/XCTest/App credit.","originalFixturesOrControllerMutated":False,"MacActions":0,"runtimeProductAcceptance":False}
out=D/"protoc-extraction-boundary-probes-r1.json";raw=(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
with out.open("xb")as f:f.write(raw)
print(json.dumps({"path":str(out),"bytes":len(raw),"sha256":sha(raw),"controls":len(rows),"passed":len(rows),"ownedProcesses":closure,"swiftTests":0,"nativeRuns":0}))
