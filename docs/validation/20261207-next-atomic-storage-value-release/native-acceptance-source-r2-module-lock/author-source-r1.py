#!/usr/bin/env python3
"""Authorized original Atomic10 source successor. Never execute generated runtime programs."""
import ast, copy, datetime, hashlib, json, os, pathlib, re, socket, stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
OLD=A/"native-acceptance-source-r1"
N=A/"native-acceptance-source-r2-module-lock"
O=A/"native-outer-r2-module-lock"
AUTH=A/"root-module-lock-source-succession-r1"
AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
RUN="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
OLD_AGENT="agent-ebb7b5e133444fe2b05edab1e3730b6d"
OLD_RUN="chat-63658821a11f4f64b8e22df46a7427eb"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
BRANCH="codex/chatgpt-wave15-next-atomic-storage-value-release-20261207"
PARENT="960f85e6e397941893717526ade8dd8b22aea888"
GRANT_SHA="e7b6d067dce491edfc917c3b7c19140f523bd7c038ebacf47bcc95104b26f7be"
AMEND_SHA="53f231e362b04a758a5cddfb77da8d5ccf2da405866b6c209673e55301767326"
SAMPLER_SHA="81807f88f5bbe9f8493e782d31fad13b49268e7ff3a2a8dea0e73210159ba1fb"
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
def sha(b):return hashlib.sha256(b).hexdigest()
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def raw(path):
    path=P(path);s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and path.resolve()==path
    b=path.read_bytes();t=path.lstat()
    assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(t.st_dev,t.st_ino,t.st_size,t.st_mtime_ns,t.st_ctime_ns)
    return b
def ident(path,b=None):
    if b is None:b=raw(path)
    return {"path":str(path),"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)}
def jb(v):return (json.dumps(v,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()
def write_new(path,b):
    path=P(path);assert N in path.parents or O in path.parents
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with path.open("xb")as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.chmod(path,0o644);assert raw(path)==b
def functions(b):
    text=b.decode();lines=text.splitlines(keepends=True)
    return {n.name:"".join(lines[n.lineno-1:n.end_lineno]).encode()for n in ast.parse(text).body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef))}
def replace(cur,old,new,label,count=None):
    if isinstance(old,str):old=old.encode()
    if isinstance(new,str):new=new.encode()
    assert old and old!=new,label
    positions=[m.start()for m in re.finditer(re.escape(old),cur)]
    assert positions,label
    if count is not None:assert len(positions)==count,(label,len(positions),count)
    pieces=[];before=0;new_positions=[]
    for i,pos in enumerate(positions):
        pieces.extend([cur[before:pos],new]);new_positions.append(pos+i*(len(new)-len(old)));before=pos+len(old)
    pieces.append(cur[before:]);out=b"".join(pieces)
    step={"label":label,"old":old.decode(),"new":new.decode(),"occurrences":len(positions),
          "oldByteOffsets":positions,"newByteOffsets":new_positions,"beforeBytes":len(cur),"afterBytes":len(out),
          "beforeSHA256":sha(cur),"afterSHA256":sha(out)}
    return out,step
def inverse(after,steps):
    cur=after
    for s in reversed(steps):
        assert sha(cur)==s["afterSHA256"]and len(cur)==s["afterBytes"]
        old=s["old"].encode();new=s["new"].encode();pieces=[];before=0
        for pos in s["newByteOffsets"]:
            assert cur[pos:pos+len(new)]==new
            pieces.extend([cur[before:pos],old]);before=pos+len(new)
        pieces.append(cur[before:]);cur=b"".join(pieces)
        assert sha(cur)==s["beforeSHA256"]and len(cur)==s["beforeBytes"]
    return cur
pending={};proofs=[]
def derive(src,dst,pairs,kind):
    initial=raw(src);cur=initial;steps=[]
    for old,new,label,count in pairs:
        if old==new:continue
        cur,s=replace(cur,old,new,label,count);steps.append(s)
    assert inverse(cur,steps)==initial
    if str(dst).endswith(".py"):ast.parse(cur.decode())
    pending[P(dst)]=cur
    proofs.append({"kind":kind,"original":ident(src,initial),"successor":ident(dst,cur),"completeIndexedInverse":True,"steps":steps})
    return cur
def copy_original(src,dst,kind):
    b=raw(src);pending[P(dst)]=b
    proofs.append({"kind":kind,"original":ident(src,b),"successor":ident(dst,b),"completeIndexedInverse":True,"steps":[]})
    return b
def own_pairs(p):
    return [(OLD_AGENT,AGENT,"actual own agent succession",None),(OLD_RUN,RUN,"actual own run succession",None),
      (f"/Users/m1/builds/pinkha-next-atomic-storage-{p}-r1-255b921a",f"/Users/m1/builds/pinkha-next-atomic-storage-{p}-r2-module-lock-255b921a-f4487ab8","new private workspace",None),
      ("/Users/m1/builds/pinkha-next-atomic-storage-controls-255b921a","/Users/m1/builds/pinkha-next-atomic-storage-controls-r2-255b921a-f4487ab8","new private controls root",None),
      (f"{p}-r1-20261207",f"{p}-r2-module-lock-20261207-f4487ab8","new one-use attempt and derived lease identity",None),
      (f"native-{p}-r1",f"native-{p}-r2-module-lock","new private control leaf",None)]
def present(src,pairs):
    content=raw(src)
    return [p for p in pairs if(p[0].encode()if isinstance(p[0],str)else p[0])in content]
def delta(a,b,path=""):
    if type(a)!=type(b):return [{"path":path,"before":a,"after":b}]
    if isinstance(a,dict):
        assert a.keys()==b.keys(),("JSON keys unchanged",path)
        return [q for k in a for q in delta(a[k],b[k],path+"/"+k)]
    if isinstance(a,list):
        assert len(a)==len(b),("JSON lengths unchanged",path)
        return [q for i,(x,y)in enumerate(zip(a,b))for q in delta(x,y,path+"/"+str(i))]
    return []if a==b else[{"path":path,"before":a,"after":b}]
gp=AUTH/"root-one-atomic-module-lock-source-allocation-r1.json"
mp=AUTH/"root-exact-validate-controls-binding-amendment-r1.json"
gb=raw(gp);mb=raw(mp);assert sha(gb)==GRANT_SHA and sha(mb)==AMEND_SHA
grant=json.loads(gb);amend=json.loads(mb)
assert grant["ownerAgent"]==AGENT and grant["ownerRun"]==RUN
assert grant["allowedNewSourcePaths"]==[str(N),str(O)]and grant["expectedCurrentHead"]==PARENT
assert grant["MacCommandsAuthorized"]is False and grant["MacSourceStageAuthorized"]is False
assert grant["newNativeAllocation"]==[0,0]and grant["oldR1SourcesProtected"]is True
assert amend["all18OuterLauncherFunctionsUnchanged"]is True and amend["nativeAuthorization"]is False
assert not N.exists()and not O.exists(),"Create-only source directories"
old_inventory={str(p):ident(p)for p in sorted(OLD.rglob("*"))if p.is_file()}
sp=B/"core40-resolver-module-lock-fix-root-r1/allocated_owned_bytes.module-lock-r2.py"
sb=raw(sp);assert len(sb)==5715 and sha(sb)==SAMPLER_SHA
ab,s1=replace(sb,"original-native40","original-native10","original Atomic10 command label",1)
ab,s2=replace(ab,".anytypecore-cohort40-owner.json",".atomic-storage-owner.json","original AtomicStorage ownership marker",1)
assert inverse(ab,[s1,s2])==sb
assert list(functions(ab))==["allocated_owned_bytes"]
sampler_proof={"root":ident(sp,sb),"adapted":ident(N/"allocated_owned_bytes.atomic-module-lock-r2.py",ab),
 "steps":[s1,s2],"fullTwoLiteralInverseToRoot81807":True,"algorithmAndGuardsUnchanged":True}
expected={
"baseline":{
"run_original_anytypecore_baseline.py":"8a0f9d415cdc8be8c60714d203c253b37ff9781baa1b9940737c4ef72418c50a",
"native-spec.json":"64ce56c7f9b843bae4ab69914c3fab2a2eeeedf98ff920a073cd5e6d51a7e19a",
"root-allocation.template.json":"2d55409ac0c6745bf74b119b8c030bdfdc7515fc194b5d72a6258107d484c838",
"remote_supervisor.py":"de49974982fad5ec83a460bc2a00a58ae7fe6d7b2eaae6044983b949ac531cdb",
"control_bootstrap.py":"f31c7256d5af4d4eb954e12125c3f08bf3c5d83775b12c87bd220111985970e1",
"read_native_closure.py":"69217262acc93072925e32bb36855dc93089fddd867ed5e31762be58813c043c",
"cancel_native.py":"f53142a4f3d48b20f26e057b5fc9a8cd8d1f258436d8763af638fe7a4190ac35",
"gcp_launcher.py":"006707f1620505100e0b88d83d7b58601719224071e3d392f8f48dd5b6738c17",
"launch-spec.template.json":"f524542e2372a9282d79dfb081b60463a8512066a4e5739e0e7e977a0b65e53f"},
"candidate":{
"run_original_anytypecore_baseline.py":"693ea90c0f1bb36f455e6af6aa3fc10142a598d6f1db9bfdd7c4099fc5bb77b5",
"native-spec.json":"304500734f54e121c9874b1824615860bf72f4124a66e14de03a1ba1945378eb",
"root-allocation.template.json":"4b322b11576b6d4040aa8a4f599a1754bd4fb01292669459797a0a5ea8cb1525",
"remote_supervisor.py":"97ffe51aea80302f30848d37fb6bbdc1a7cd179effcefad8b67ab3cd9c802b29",
"control_bootstrap.py":"231c9db66c4c8a98cb551459b4d9435d0a046d2700f451516fa931182e23110d",
"read_native_closure.py":"f99c1fc7754829ea873a8ba7b01ca41f430d9edbe100ea3dd956971d242b8f91",
"cancel_native.py":"96ac114322c868da655cdce9a32ae0506a07700aa124bde3ebd6ba90c7ee956a",
"gcp_launcher.py":"63df27754f7e6b7204d21fd3aaa8002f8d1ed6e0fa1cb1078f6acfdda02b1695",
"launch-spec.template.json":"8009f5ae8a0ad04b28a9041b2e392ca4bc52667baa151b6911f012dd9673f99d"}}
summaries={};function_proofs=[];json_proofs=[]
for profile in("baseline","candidate"):
    sd=OLD/profile;nd=N/profile;od=O/profile
    for name,h in expected[profile].items():assert sha(raw(sd/name))==h,(profile,name)
    pairs=own_pairs(profile)
    old_native=raw(sd/"run_original_anytypecore_baseline.py");of=functions(old_native)
    assert len(of)==(43 if profile=="baseline"else 44)
    ps=[(of["allocated_owned_bytes"],ab,"Root-approved sampler with exactly two Atomic consumer literals",1)]+present(sd/"run_original_anytypecore_baseline.py",pairs)
    native=derive(sd/"run_original_anytypecore_baseline.py",nd/"run_original_anytypecore_baseline.py",ps,"original native controller")
    nf=functions(native);assert of.keys()==nf.keys()
    changed=[k for k in of if of[k]!=nf[k]]
    assert changed==["allocated_owned_bytes","validate_controls"],changed
    assert nf["allocated_owned_bytes"]==ab
    old_ast=ast.parse(of["validate_controls"].decode());new_ast=ast.parse(nf["validate_controls"].decode())
    oc=[n.value for n in ast.walk(old_ast)if isinstance(n,ast.Constant)]
    nc=[n.value for n in ast.walk(new_ast)if isinstance(n,ast.Constant)]
    assert len(oc)==len(nc)
    cc=[{"old":x,"new":y}for x,y in zip(oc,nc)if x!=y]
    assert len(cc)==2 and all(isinstance(x["old"],str)and isinstance(x["new"],str)for x in cc)
    restore_values={x["new"]:x["old"]for x in cc}
    class Restore(ast.NodeTransformer):
        def visit_Constant(self,node):
            if isinstance(node.value,str)and node.value in restore_values:node.value=restore_values[node.value]
            return node
    assert ast.dump(Restore().visit(new_ast),include_attributes=False)==ast.dump(old_ast,include_attributes=False)
    function_proofs.append({"profile":profile,"file":"run_original_anytypecore_baseline.py","total":len(of),"rawUnchanged":len(of)-2,
     "onlyChangedFunctions":changed,"validateControlsExactlyTwoConstants":cc,
     "allFunctions":[{"name":k,"originalSHA256":sha(of[k]),"successorSHA256":sha(nf[k]),"rawUnchanged":of[k]==nf[k]}for k in of]})
    nh=sha(native)
    ns=derive(sd/"native-spec.json",nd/"native-spec.json",
      present(sd/"native-spec.json",pairs)+[(expected[profile]["run_original_anytypecore_baseline.py"],nh,"new exact controller hash",1)],
      "original native spec with own bindings")
    pending[od/"native-spec.json"]=ns
    proofs.append({**copy.deepcopy(proofs[-1]),"successor":ident(od/"native-spec.json",ns),"kind":"outer byte-identical native spec"})
    nsh=sha(ns);oldspec=json.loads(raw(sd/"native-spec.json"));spec=json.loads(ns)
    assert spec["source"]==grant["originalBaselineSource"if profile=="baseline"else"originalCandidateSource"]
    assert spec["executionBinding"]is None and all(v is None for v in spec["sourceReview"].values())
    assert spec["methods"]==10 and spec["expectedCases"]==oldspec["expectedCases"]
    for k in("dependencies","originalPackage","peers","timeoutsSeconds","inputs"):assert spec[k]==oldspec[k]
    assert(spec["nativeDiskBytes"],spec["nativeMemoryBytes"],spec["sourceDiskBytes"],spec["sourceMemoryBytes"])==(2684354560,2147483648,167772160,268435456)
    if profile=="candidate":
        assert spec["baselinePrerequisite"]is None and spec["inputs"][-1]=={"bytes":None,"mode":"100644","path":"accepted-baseline-disposition.json","sha256":None}
    for row in spec["inputs"]:
        if row["sha256"]is None:
            assert profile=="candidate"and row["path"]=="accepted-baseline-disposition.json"
            assert not(sd/"inputs"/row["path"]).exists()
            continue
        data=copy_original(sd/"inputs"/row["path"],nd/"inputs"/row["path"],"unchanged original runtime input")
        assert len(data)==row["bytes"]and sha(data)==row["sha256"]and data==raw(OLD/"inputs"/row["path"])
    hashes={}
    for name in("remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
        ps=present(sd/name,pairs);old=raw(sd/name)
        if expected[profile]["run_original_anytypecore_baseline.py"].encode()in old:
            ps.append((expected[profile]["run_original_anytypecore_baseline.py"],nh,"new exact controller hash",1))
        data=derive(sd/name,od/name,ps,"original outer source with own bindings")
        oldf=functions(old);newf=functions(data);assert oldf==newf,(profile,name,"outer function changed")
        function_proofs.append({"profile":profile,"file":name,"total":len(oldf),"rawUnchanged":len(oldf),
         "allFunctions":[{"name":k,"originalSHA256":sha(v),"successorSHA256":sha(newf[k]),"rawUnchanged":True}for k,v in oldf.items()]})
        hashes[name]=sha(data)
    ps=present(sd/"gcp_launcher.py",pairs)+[
      (f'TRANSPORT_ROOT=BASE/"atomic-storage-release-preclaim/native-acceptance-source-r1/{profile}"',
       f'TRANSPORT_ROOT=BASE/"atomic-storage-release-preclaim/native-outer-r2-module-lock/{profile}"',"new GCP transport namespace",1),
      (f'SOURCE_ROOT=BASE/"atomic-storage-release-preclaim/native-acceptance-source-r1/{profile}"',
       f'SOURCE_ROOT=BASE/"atomic-storage-release-preclaim/native-acceptance-source-r2-module-lock/{profile}"',"new GCP native source namespace",1),
      (str(sd/"root-controller-source-review-r1.json"),str(nd/"root-controller-source-review-r1.json"),"new current controller review, still UNBOUND",1),
      (str(sd/"root-whole-outer-source-review-r1.json"),str(od/"root-whole-outer-source-review-r1.json"),"new current outer review, still UNBOUND",1)]
    th={"run_original_anytypecore_baseline.py":nh,"native-spec.json":nsh,**hashes}
    for name in("run_original_anytypecore_baseline.py","native-spec.json","remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
        ps.append((expected[profile][name],th[name],"new exact "+name+" hash",1))
    launcher=derive(sd/"gcp_launcher.py",od/"gcp_launcher.py",ps,"original GCP launcher")
    assert functions(raw(sd/"gcp_launcher.py"))==functions(launcher)and len(functions(launcher))==18
    function_proofs.append({"profile":profile,"file":"gcp_launcher.py","total":18,"rawUnchanged":18,
     "allFunctions":[{"name":k,"originalSHA256":sha(v),"successorSHA256":sha(v),"rawUnchanged":True}for k,v in functions(launcher).items()]})
    hashes["gcp_launcher.py"]=sha(launcher)
    ps=present(sd/"root-allocation.template.json",pairs)
    for name in("run_original_anytypecore_baseline.py","native-spec.json","remote_supervisor.py"):
        ps.append((expected[profile][name],th[name],"new exact "+name+" hash",1))
    ar=derive(sd/"root-allocation.template.json",od/"root-allocation.template.json",ps,"inert original allocation template")
    alloc=json.loads(ar)
    assert alloc["authorized"]is False and alloc["candidateAuthorized"]is(profile=="candidate")
    assert alloc["rootAuthorizationReference"]is None and alloc["rootSourceReviewSHA256"]is None
    assert alloc["agent_id"]==AGENT and alloc["run"]==RUN
    if profile=="candidate":assert alloc["baselineActualMethods"]is None and alloc["baselineDispositionSHA256"]is None
    ps=present(sd/"launch-spec.template.json",pairs)+[
      (str(sd/"root-allocation.json"),str(od/"root-allocation.json"),"new actual allocation locator, UNBOUND and absent",1),
      (str(sd/"root-controller-source-review-r1.json"),str(nd/"root-controller-source-review-r1.json"),"new current controller review, still UNBOUND",1),
      (str(sd/"root-whole-outer-source-review-r1.json"),str(od/"root-whole-outer-source-review-r1.json"),"new current outer review, still UNBOUND",1)]
    th.update(hashes)
    for name in("run_original_anytypecore_baseline.py","native-spec.json","remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py","gcp_launcher.py"):
        ps.append((expected[profile][name],th[name],"new exact "+name+" hash",1))
    lr=derive(sd/"launch-spec.template.json",od/"launch-spec.template.json",ps,"inert original launch template")
    launch=json.loads(lr)
    assert launch["nativeAllocation"]is False and launch["candidateAuthorized"]is(profile=="candidate")
    for k in("executionBinding","allocationSHA256","rootAuthorizationReference","rootSourceReviewSHA256"):assert launch[k]is None
    assert launch["peers"]==oldspec["peers"]
    if profile=="candidate":
        assert launch["baselinePrerequisite"]is None and launch["reviewInputs"]["actual-baseline-disposition"]=={"path":None,"sha256":None}
        assert nf["accepted_baseline_prerequisite"]==of["accepted_baseline_prerequisite"]
    assert launch["reviewInputs"]["controller"]["sha256"]is None and launch["reviewInputs"]["whole-new-outer-review"]["sha256"]is None
    assert launch["reviewInputs"]["whole-original-package-route"]==json.loads(raw(sd/"launch-spec.template.json"))["reviewInputs"]["whole-original-package-route"]
    rn=next(n for n in ast.parse(launcher.decode()).body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=="expected_reviews"for t in n.targets))
    assert ast.literal_eval(rn.value)==launch["reviewInputs"]
    route=copy_original(sd/"existing-ubuntu-mac1-route-r3.json",od/"existing-ubuntu-mac1-route-r3.json","unchanged original strict SSH route")
    assert sha(route)=="5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4"
    for name,data in(("native-spec.json",ns),("root-allocation.template.json",ar),("launch-spec.template.json",lr)):
        json_proofs.append({"profile":profile,"file":name,"allSemanticChanges":delta(json.loads(raw(sd/name)),json.loads(data))})
    for path,b in pending.items():
        if path.parent in(nd,od)and path.suffix in(".py",".json")and path.name!="existing-ubuntu-mac1-route-r3.json":
            for stale in(f"{profile}-r1-20261207",f"native-{profile}-r1",f"/Users/m1/builds/pinkha-next-atomic-storage-{profile}-r1-255b921a",OLD_AGENT,OLD_RUN):
                assert stale.encode()not in b,(path,"stale runtime binding",stale)
    summaries[profile]={"source":spec["source"],"attempt":spec["attempt"],"work":spec["work"],"control":spec["control"],
      "GCPSource":str(nd),"GCPTransport":str(od),"GCPExecutionDirectory":launch["gcpExecutionDirectory"],
      "controller":ident(nd/"run_original_anytypecore_baseline.py",native),"nativeSpec":ident(nd/"native-spec.json",ns),
      "outer":{name:ident(od/name,pending[od/name])for name in hashes},
      "allocationTemplate":ident(od/"root-allocation.template.json",ar),"launchTemplate":ident(od/"launch-spec.template.json",lr),
      "expectedMethods":spec["expectedCases"],"originalInputFiles":10,"unboundCandidateExtraInput":profile=="candidate",
      "candidateProfileMarker":profile=="candidate","actualAuthorization":False,"currentRootReviews":"UNBOUND",
      "currentExecutionBinding":None,"actualBaselineDisposition":"UNBOUND"if profile=="candidate"else"NOT_RUN",
      "rawUnchangedNativeFunctions":len(of)-2,"all18LauncherFunctionsExact":True,"MacStaged":False,"NativeExecuted":False}
pkg=json.loads(raw(OLD/"inputs/original-package-inputs.json"))
bodies={x["path"]:x["content"].encode()for x in pkg["originalBodies"]};assert len(bodies)==68
fixture=pkg["newIdenticalFixture"];fb=fixture["content"].encode()
assert len(fb)==27334 and sha(fb)=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
assert len(re.findall(rb"^    func test[A-Za-z0-9_]+\(",fb,re.M))==10
candidate=pkg["candidateOnlyReplacement"];package_proofs=[]
for profile,total in(("baseline",150664),("candidate",150745)):
    rows=dict(bodies);rows[fixture["path"]]=fb
    if profile=="candidate":rows[candidate["path"]]=candidate["content"].encode()
    mapping=pkg[profile+"Files"];assert set(rows)==set(mapping)and len(rows)==69
    for name,b in rows.items():
        item=mapping[name];assert len(b)==item["bytes"]and sha(b)==item["sha256"]and blob(b)==item["gitBlob"]and item["gitMode"]=="100644",(profile,name)
    assert sum(map(len,rows.values()))==total
    package_proofs.append({"profile":profile,"source":pkg[profile],"wholeSourceFiles":69,"wholeSourceBytes":total,
      "allEmbeddedFullBodiesHashAndGitBlobExact":True,"fixture":{k:fixture[k]for k in("path","bytes","sha256","gitBlob")}})
dep=json.loads(raw(OLD/"inputs/original-dependency-git-map.json"))
assert len(dep["consumedPins"])==3 and dep["trackedEntries"]==1028 and dep["regularFiles"]==1026 and dep["literalSymlinks"]==2
assert dep["originalAppPinEntries"]==80 and len(json.loads(raw(OLD/"inputs/original-App-Package.resolved"))["pins"])==80
membership=json.loads(raw(OLD/"inputs/original-target-membership.json"))
assert membership["newMethodCount"]==10 and len(membership["newMethods"])==10
for p,d in old_inventory.items():assert ident(p)==d,("old source changed during derivation",p)
assert not N.exists()and not O.exists(),"Create-only check before writes"
# All executable output was constructed and verified before the following create-only writes.
N.mkdir(mode=0o700);O.mkdir(mode=0o700)
owner={"schema":"pinkha-atomic-source-successor-owner/1","atUTC":NOW,"agent_id":AGENT,"run":RUN,"conversation_id":CONVERSATION,
 "grant":ident(gp,gb),"amendment":ident(mp,mb),"sourceDiskMiB":160,"sourceMemoryMiB":256,
 "oldR1Protected":True,"previousWorkerIdentityNotReused":True,"MacCommands":0,"NativeCommands":0}
for path in(N/"ownership-and-boundary-r1.json",O/"ownership-and-boundary-r1.json"):write_new(path,jb(owner))
write_new(N/"author-source-r1.py",raw(__file__))
write_new(N/"root-one-atomic-module-lock-source-allocation-r1.json",gb)
write_new(N/"root-exact-validate-controls-binding-amendment-r1.json",mb)
write_new(N/"allocated_owned_bytes.atomic-module-lock-r2.py",ab)
for path,b in sorted(pending.items()):write_new(path,b)
for p,d in old_inventory.items():assert ident(p)==d,("old source changed after create-only writes",p)
controls=[ident(p,b)for p,b in sorted(pending.items())];control_bytes=sum(len(v)for v in pending.values())
freeze={"schema":"pinkha-atomic-whole-source-module-lock-successor-freeze/1","atUTC":NOW,
 "status":"SOURCE_IMPLEMENTED_FROZEN_UNBOUND_NO_MAC_NO_NATIVE","agent_id":AGENT,"run":RUN,"conversation_id":CONVERSATION,
 "grant":ident(gp,gb),"validateControlsAmendment":ident(mp,mb),"branch":BRANCH,"expectedParent":PARENT,
 "oldOriginalInventory":list(old_inventory.values()),"originalR1AllFilesRemainExact":True,"sampler":sampler_proof,
 "wholeSourceInverses":proofs,"functionProofs":function_proofs,"jsonSemanticChanges":json_proofs,
 "allFrozenControls":controls,"frozenControlCount":len(controls),"frozenControlBytes":control_bytes,"profiles":summaries,"originalPackageProof":package_proofs,
 "originalDependencies":{"pins":3,"trackedEntries":1028,"regularFiles":1026,"literalSymlinks":2,"fullAppPins":80,
 "sourceMapSHA256":sha(raw(OLD/"inputs/original-dependency-git-map.json"))},
 "retainedSafety":{"all18LauncherFunctionsExactPerProfile":True,"allOtherOuterHelperBodiesExact":True,
 "rawUnchangedNativeFunctions":{"baseline":41,"candidate":42},"onlyTwoNativeFunctionsChanged":True,
 "allResourceCeilingsAndTimeoutsOriginal":True,"candidateActualBaselinePrerequisiteFunctionExact":True,
 "originalCandidateAuthorizedTrueIsInertProfileMarker":True,"currentReviewsAndGrantsUnbound":True,
 "sourcePeerForecastsHistoricalUnchangedRequireFreshActualBindingBeforeExecution":True,
 "oldInputsAndPreviousRootReviewsRetainedAtOriginalPaths":True,"noFalseCacheReuseOrOwnerRelease":True},
 "actualVerification":{"PythonASTParsed":True,"fullIndexedByteInversesVerified":True,"generatedRuntimeProgramsExecuted":0,
 "SwiftCommands":0,"XcodeCommands":0,"SSHCommands":0,"MacCommands":0,"NativeTests":0,"AppTests":0,"performanceClaims":False},
 "diagnostics":[{"scope":"read-only schema intake","issue":"originalBodies is a list, not a mapping","observed":"AttributeError before source writes",
 "resolution":"Complete declared list read; every embedded body validated against the original Git/blob map","productOrControlWrites":0},
 {"scope":"local orchestration construction","issue":"Markdown backticks inside a JavaScript raw template","observed":"JavaScript parse rejection before Sentinel was called",
 "resolution":"Use plain quoted source identifiers in explanatory prose","productOrControlWrites":0}]}
fp=N/"whole-source-inverse-and-control-freeze-r1.json";write_new(fp,jb(freeze))
plan={"schema":"pinkha-atomic-module-lock-source-plan/1","status":freeze["status"],"owner":owner,"wholeFreeze":ident(fp),
 "profiles":summaries,"frozenControls":len(controls),"frozenControlBytes":control_bytes,"originalPackage":package_proofs,
 "sourceScope":"Original AtomicStorage10 acceptance controls only; product and fixture commits unchanged.",
 "sourceFix":"Root81807 sampler with only native10 and atomic-owner consumer literals; exactly two validate_controls own path/attempt literals.",
 "mechanisms":"All remaining native logic and all18 launcher helpers, supervisor/bootstrap/closure helper bodies preserved.",
 "currentRootReviews":"UNBOUND","actualExecution":"NOT_RUN","MacStage":"NOT_RUN","actualGrants":"NONE",
 "futureGate":"Independent whole-source review, exact public body readback, fresh Mac admission and separate one-use Root grant.",
 "candidateGate":"Original candidateAuthorized=true is an inert profile marker. Actual allocation=false; accepted baseline disposition remains absent."}
for path in(N/"PLAN.json",O/"PLAN.json"):write_new(path,jb(plan))
readme="""# Original AtomicStorage10 module-lock source successor

This is the authorized GCP source continuation of the original AtomicStorage
native acceptance controller and outer lifecycle. The product remains at
e1d56f2a1474cb486e1acd475670470fe6b7be5a; its fixture-only baseline remains at
523cfc1622fa9b7ea749fb4b95b0f8f6d614e771. All ten fixture methods, all 69
whole-package source files, three consumed pins, 1,028 dependency entries
and the original 80 App pins are unchanged.

The Root-approved 81807 sampler narrowly handles a disappearing owned
two-level Swift module-cache .pcm.lock while the retained original resolver
or Native child is live. Its ownership checks, live-process-object checks,
ENOENT restriction, ancestor checks, finite evidence and node bounds,
two-sweep maximum observation, and strict closed/source behavior are
unchanged. Atomic consumes exactly two different literals: original-native10
and .atomic-storage-owner.json. The indexed inverse restores the complete
Root sampler byte-for-byte.

The original validate_controls() also contains a hard-coded control path
and attempt. Root amendment 53f231e3 permits changing exactly those two
literal values. No control validation logic changed. Consequently 41 of 43
baseline functions and 42 of 44 candidate functions remain raw-byte exact.
All 18 launcher helpers per profile and all other outer helper bodies remain
raw-byte exact. Whole-file inverses cover every remaining own identity, path,
attempt and resulting hash binding.

The new worker is agent 8af61d3d52e94198b2d2a0e250635bbb / run
f4487ab8e6b34c8dabbdda5d676e76ed. Old R1 files, original input provenance and
historical review locations remain protected. New current controller and
outer review paths are deliberately UNBOUND. Original historical peer
forecasts are preserved and require fresh actual binding before execution.

The candidate's original candidateAuthorized=true is an inert profile
marker. Actual allocation and Native allocation remain false, execution
bindings remain null, and its original mandatory accepted-baseline
prerequisite remains null and absent. No baseline qualification is inferred.

Verification is source verification: complete indexed whole-file inverses,
AST parsing, literal/logic comparison, embedded original package body and
Git/blob checks, and exact control/hash bindings. No generated controller or
launcher was executed. No Mac stage, SSH, Swift, Xcode, Native, App, runtime,
performance or release result is claimed.

See whole-source-inverse-and-control-freeze-r1.json and PLAN.json for exact
source tuples, full inverse steps, original inputs and outstanding gates.
"""
write_new(N/"README.md",readme.encode())
pubfiles=[ident(p)for root in(N,O)for p in sorted(root.rglob("*"))if p.is_file()]
pub={"schema":"pinkha-atomic-source-publication-inventory/1","atUTC":NOW,"branch":BRANCH,"expectedParent":PARENT,
 "docsPrefix":"docs/validation/20261207-next-atomic-storage-value-release/","relativeTo":str(A),
 "files":pubfiles,"fileCount":len(pubfiles),"bytes":sum(x["bytes"]for x in pubfiles),"runtimeSourceFrozen":True,"sourceOnly":True}
write_new(N/"publication-source-inventory-r1.json",jb(pub))
print(json.dumps({"status":freeze["status"],"freeze":ident(fp),"sourceControls":len(controls),"sourceBytes":control_bytes,
 "sourcePublicationFilesWithoutInventory":len(pubfiles),"sourcePublicationBytesWithoutInventory":pub["bytes"],
 "publicationInventory":ident(N/"publication-source-inventory-r1.json"),
 "profiles":{k:{"controller":v["controller"],"nativeSpec":v["nativeSpec"],"launcher":v["outer"]["gcp_launcher.py"],
 "attempt":v["attempt"],"work":v["work"],"control":v["control"]}for k,v in summaries.items()},
 "oldR1Unchanged":True,"MacCommands":0,"NativeCommands":0},sort_keys=True))
