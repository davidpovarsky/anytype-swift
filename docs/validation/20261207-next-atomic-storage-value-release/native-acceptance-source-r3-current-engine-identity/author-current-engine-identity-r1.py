#!/usr/bin/env python3
"""Root-authorized original Atomic10 current Engine identity SOURCE EDITOR. Never execute generated runtime programs."""
import ast,copy,datetime,difflib,hashlib,json,os,pathlib,re,socket,stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
OLD_R1=A/"native-acceptance-source-r1"
OLD_N=A/"native-acceptance-source-r2-module-lock"
OLD_O=A/"native-outer-r2-module-lock"
N=A/"native-acceptance-source-r3-current-engine-identity"
O=A/"native-outer-r3-current-engine-identity"
EDITOR="agent-e5f3e53795564c35a8d9e0db3f7368b4"
EDITOR_RUN="chat-3c33b21eeb3f4aae90058dc1f3074308"
NATIVE_AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
NATIVE_RUN="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
OLD_ENGINE="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
BRANCH="codex/chatgpt-wave15-next-atomic-storage-value-release-20261207"
PARENT="bbcbf0b3154214531c585a2e3c6f38dbf338bccf"
GRANT_SHA="bdfc1e23231729d83a4f69b21f6cc057225771cc33789f69ef41363c9e66ec3d"
NOW=datetime.datetime.now(datetime.timezone.utc).isoformat()
assert socket.gethostname()=="development-server" and os.getuid()==os.geteuid()==0
pending={};proofs=[]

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


gp=A/"root-current-engine-identity-source-allocation-r1.json"
gb=raw(gp);assert len(gb)==56068 and sha(gb)==GRANT_SHA
grant=json.loads(gb)
assert grant["authorized"] is True and grant["nativeAuthorized"] is False and grant["MacCallsAuthorized"] is False
assert grant["sourceEditor"]=={"agent":EDITOR,"run":EDITOR_RUN}
assert grant["sourceEditorBudgetMiB"]==[64,256]
assert grant["originalAtomicProductAndNativeOwnerRetained"]["agent"]==NATIVE_AGENT
assert grant["originalAtomicProductAndNativeOwnerRetained"]["run"]==NATIVE_RUN
assert grant["createOnlyNamespaces"]["native"]==str(N) and grant["createOnlyNamespaces"]["outer"]==str(O)
assert json.loads(raw(N/"source-owner.json"))["sourceEditor"]==grant["sourceEditor"]
assert raw(N/"root-current-engine-identity-source-allocation-r1.json")==gb
assert json.loads(raw(N/"accepted-r2-reviews-public-readback-r1.json"))["commit"]==PARENT
old_freeze_path=OLD_N/"whole-source-inverse-and-control-freeze-r1.json"
old_freeze_raw=raw(old_freeze_path)
assert sha(old_freeze_raw)=="801b391bfabe881da1665655665f68306da47f0cc8e44a51e683185fa974a1a5"
old_freeze=json.loads(old_freeze_raw)
assert old_freeze["frozenControlCount"]==42 and old_freeze["frozenControlBytes"]==1367435
for row in old_freeze["allFrozenControls"]:assert ident(row["path"])==row
old_inventory={str(p):ident(p) for root in (OLD_R1,OLD_N,OLD_O) for p in sorted(root.rglob("*")) if p.is_file()}
sampler_path=OLD_N/"allocated_owned_bytes.atomic-module-lock-r2.py"
sampler=raw(sampler_path)
assert sha(sampler)=="c6761ff7a9474acf2219df40361779907eecb303ead595ed9663e58710e27d30"
old_author_path=OLD_N/"author-source-r1.py"
old_author=raw(old_author_path);assert sha(old_author)=="d1425ee6688eb76097f8126605087830dd0cea1310067cad7714eaa4f1f24a97"
old_helpers=functions(old_author);new_helpers=functions(raw(__file__))
helper_names=["sha","blob","raw","ident","jb","write_new","functions","replace","inverse","derive","copy_original","present","delta"]
assert all(old_helpers[k]==new_helpers[k] for k in helper_names)
author_helper_proof={"original":ident(old_author_path,old_author),"successor":ident(__file__),"exactHelperCount":len(helper_names),"allHelpers":[{"name":k,"bytes":len(old_helpers[k]),"sha256":sha(old_helpers[k]),"rawUnchanged":True} for k in helper_names]}
profile_grants={x["profile"]:x for x in grant["exactOwnProfileReplacements"]}
def own_pairs(profile):
    q=profile_grants[profile]
    spec=json.loads(raw(OLD_N/profile/"native-spec.json"))
    old_control=spec["control"];new_control=q["proposedControl"]
    return [(spec["work"],q["topLevelOwnWork"]["proposedNew"],"fresh original-owner private workspace",None),
            (str(P(old_control).parent),str(P(new_control).parent),"fresh original-owner private controls root",None),
            (spec["attempt"],q["proposedAttempt"],"fresh one-use attempt and derived lease identity",None),
            (P(old_control).name,P(new_control).name,"fresh private control leaf",None)]
def source_path_pairs():
    return [(OLD_N.name,N.name,"fresh GCP native source namespace and current-review locator",None),
            (OLD_O.name,O.name,"fresh GCP outer source namespace and current-review locator",None)]
def numerical_constants(b):
    return [(type(x.value).__name__,x.value) for x in ast.walk(ast.parse(b.decode())) if isinstance(x,ast.Constant) and isinstance(x.value,(int,float,bool))]
summaries={};function_proofs=[];json_proofs=[];native_literal_proofs=[]
for profile in ("baseline","candidate"):
    sn=OLD_N/profile;so=OLD_O/profile;nd=N/profile;od=O/profile
    old_native=raw(sn/"run_original_anytypecore_baseline.py")
    of=functions(old_native);assert len(of)==(43 if profile=="baseline" else 44)
    assert of["allocated_owned_bytes"]==sampler
    assert old_native.count(OLD_ENGINE.encode())==2
    pairs=own_pairs(profile)
    native=derive(sn/"run_original_anytypecore_baseline.py",nd/"run_original_anytypecore_baseline.py",
                  [(OLD_ENGINE,EDITOR,"actual current Engine peer identity in both original allowlists",2)]+present(sn/"run_original_anytypecore_baseline.py",pairs),
                  "original native controller; exact current Engine identity")
    nf=functions(native);assert of.keys()==nf.keys()
    changed=[k for k in of if of[k]!=nf[k]];assert changed==["validate_controls"],changed
    assert nf["allocated_owned_bytes"]==sampler
    old_ast=ast.parse(of["validate_controls"].decode());new_ast=ast.parse(nf["validate_controls"].decode())
    old_constants=[n.value for n in ast.walk(old_ast) if isinstance(n,ast.Constant)]
    new_constants=[n.value for n in ast.walk(new_ast) if isinstance(n,ast.Constant)]
    assert len(old_constants)==len(new_constants)
    constant_changes=[{"old":a,"new":b} for a,b in zip(old_constants,new_constants) if a!=b]
    expected_constants=[{"old":x["old"],"new":x["new"]} for x in profile_grants[profile]["insideValidateControls"] for _ in range(x["occurrences"])]
    assert sorted((x["old"],x["new"]) for x in constant_changes)==sorted((x["old"],x["new"]) for x in expected_constants)
    assert len(constant_changes)==4
    restorations={x["new"]:x["old"] for x in constant_changes}
    class Restore(ast.NodeTransformer):
        def visit_Constant(self,node):
            if isinstance(node.value,str) and node.value in restorations:node.value=restorations[node.value]
            return node
    assert ast.dump(Restore().visit(new_ast),include_attributes=False)==ast.dump(old_ast,include_attributes=False)
    assert numerical_constants(old_native)==numerical_constants(native)
    function_proofs.append({"profile":profile,"file":"run_original_anytypecore_baseline.py","total":len(of),"rawUnchanged":len(of)-1,
        "onlyChangedFunctions":changed,"validateControlsExactlyFourConstants":constant_changes,
        "allFunctions":[{"name":k,"originalSHA256":sha(of[k]),"successorSHA256":sha(nf[k]),"rawUnchanged":of[k]==nf[k]} for k in of]})
    native_literal_proofs.append({"profile":profile,"exactFourConstants":constant_changes,"restoredASTExact":True,"allNumericalConstantsExact":True})
    nh=sha(native);old_nh=sha(old_native)
    spec_pairs=[(OLD_ENGINE,EDITOR,"actual current Engine peer row; numeric floor unchanged",1)]+present(sn/"native-spec.json",pairs)+[(old_nh,nh,"new exact controller hash",1)]
    ns=derive(sn/"native-spec.json",nd/"native-spec.json",spec_pairs,"original native spec with exact current Engine and own bindings")
    assert raw(so/"native-spec.json")==raw(sn/"native-spec.json")
    ns_outer=derive(so/"native-spec.json",od/"native-spec.json",spec_pairs,"outer byte-identical original native spec")
    assert ns_outer==ns
    spec=json.loads(ns);oldspec=json.loads(raw(sn/"native-spec.json"));nsh=sha(ns);old_nsh=sha(raw(sn/"native-spec.json"))
    assert spec["source"]==("523cfc1622fa9b7ea749fb4b95b0f8f6d614e771" if profile=="baseline" else "e1d56f2a1474cb486e1acd475670470fe6b7be5a")
    assert spec["executionBinding"] is None and all(v is None for v in spec["sourceReview"].values())
    assert spec["methods"]==10 and spec["expectedCases"]==oldspec["expectedCases"]
    for k in ("dependencies","originalPackage","timeoutsSeconds","inputs","resultPolicy","lifecycle","routeSource","ownership"):
        assert spec[k]==oldspec[k],(profile,k)
    expected_peers=copy.deepcopy(oldspec["peers"]);assert expected_peers[1]["agent_id"]==OLD_ENGINE
    expected_peers[1]["agent_id"]=EDITOR
    assert spec["peers"]==expected_peers
    assert (spec["peers"][1]["diskBytes"],spec["peers"][1]["memoryBytes"])==(67108864,268435456)
    assert (spec["nativeDiskBytes"],spec["nativeMemoryBytes"],spec["sourceDiskBytes"],spec["sourceMemoryBytes"])==(2684354560,2147483648,167772160,268435456)
    assert spec["resultPolicy"]["candidateAuthorized"] is False
    if profile=="candidate":
        assert spec["baselinePrerequisite"] is None
        assert spec["inputs"][-1]=={"bytes":None,"mode":"100644","path":"accepted-baseline-disposition.json","sha256":None}
        assert nf["accepted_baseline_prerequisite"]==of["accepted_baseline_prerequisite"]
    for row in spec["inputs"]:
        if row["sha256"] is None:
            assert profile=="candidate" and row["path"]=="accepted-baseline-disposition.json"
            assert not (sn/"inputs"/row["path"]).exists() and not (nd/"inputs"/row["path"]).exists()
            continue
        data=copy_original(sn/"inputs"/row["path"],nd/"inputs"/row["path"],"unchanged complete original runtime input")
        assert len(data)==row["bytes"] and sha(data)==row["sha256"]
        assert data==raw(OLD_R1/"inputs"/row["path"])
    hashes={}
    for name in ("remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
        old=raw(so/name)
        ps=present(so/name,pairs)+present(so/name,[(old_nh,nh,"new exact controller hash",1),(old_nsh,nsh,"new exact source spec hash",1)])
        data=derive(so/name,od/name,ps,"original outer source; own bindings and resulting hashes only")
        oldf=functions(old);newf=functions(data)
        assert oldf==newf,(profile,name,"outer function changed")
        assert numerical_constants(old)==numerical_constants(data)
        function_proofs.append({"profile":profile,"file":name,"total":len(oldf),"rawUnchanged":len(oldf),"allNumericalConstantsExact":True,
            "allFunctions":[{"name":k,"originalSHA256":sha(v),"successorSHA256":sha(newf[k]),"rawUnchanged":True} for k,v in oldf.items()]})
        hashes[name]=sha(data)
    hash_changes=[(old_nh,nh,"new exact controller hash",1),(old_nsh,nsh,"new exact native spec hash",1)]
    for name in ("remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
        hash_changes.append((sha(raw(so/name)),hashes[name],"new exact "+name+" hash",1))
    launcher=derive(so/"gcp_launcher.py",od/"gcp_launcher.py",
        present(so/"gcp_launcher.py",pairs)+present(so/"gcp_launcher.py",source_path_pairs())+hash_changes,
        "original GCP launcher; namespace/hash changes only")
    old_launcher=raw(so/"gcp_launcher.py")
    assert functions(old_launcher)==functions(launcher) and len(functions(launcher))==18
    assert numerical_constants(old_launcher)==numerical_constants(launcher)
    function_proofs.append({"profile":profile,"file":"gcp_launcher.py","total":18,"rawUnchanged":18,"allNumericalConstantsExact":True,
        "allFunctions":[{"name":k,"originalSHA256":sha(v),"successorSHA256":sha(v),"rawUnchanged":True} for k,v in functions(launcher).items()]})
    hashes["gcp_launcher.py"]=sha(launcher)
    allocation_changes=[(old_nh,nh,"new exact controller hash",1),(old_nsh,nsh,"new exact native spec hash",1),
        (sha(raw(so/"remote_supervisor.py")),hashes["remote_supervisor.py"],"new exact supervisor hash",1)]
    ar=derive(so/"root-allocation.template.json",od/"root-allocation.template.json",
        present(so/"root-allocation.template.json",pairs)+allocation_changes,"inert original allocation template")
    alloc=json.loads(ar)
    assert alloc["authorized"] is False and alloc["candidateAuthorized"] is (profile=="candidate")
    assert alloc["rootAuthorizationReference"] is None and alloc["rootSourceReviewSHA256"] is None
    assert alloc["agent_id"]==NATIVE_AGENT and alloc["run"]==NATIVE_RUN
    assert (alloc["nativeDiskBytes"],alloc["nativeMemoryBytes"])==(2684354560,2147483648)
    if profile=="candidate":assert alloc["baselineActualMethods"] is None and alloc["baselineDispositionSHA256"] is None
    launch_hashes=hash_changes+[(sha(old_launcher),hashes["gcp_launcher.py"],"new exact launcher hash",1)]
    lr=derive(so/"launch-spec.template.json",od/"launch-spec.template.json",
        [(OLD_ENGINE,EDITOR,"actual current Engine peer row; numeric floor unchanged",1)]+present(so/"launch-spec.template.json",pairs)+present(so/"launch-spec.template.json",source_path_pairs())+launch_hashes,
        "inert original launch template with current Engine identity")
    launch=json.loads(lr)
    assert launch["nativeAllocation"] is False and launch["candidateAuthorized"] is (profile=="candidate")
    assert launch["agent_id"]==NATIVE_AGENT and launch["run"]==NATIVE_RUN
    for k in ("executionBinding","allocationSHA256","rootAuthorizationReference","rootSourceReviewSHA256"):assert launch[k] is None
    assert launch["peers"]==spec["peers"]
    assert launch["reviewInputs"]["controller"]["sha256"] is None
    assert launch["reviewInputs"]["whole-new-outer-review"]["sha256"] is None
    assert launch["reviewInputs"]["controller"]["path"]==str(nd/"root-controller-source-review-r1.json")
    assert launch["reviewInputs"]["whole-new-outer-review"]["path"]==str(od/"root-whole-outer-source-review-r1.json")
    if profile=="candidate":
        assert launch["baselinePrerequisite"] is None and launch["reviewInputs"]["actual-baseline-disposition"]=={"path":None,"sha256":None}
    expected_reviews=next(n for n in ast.parse(launcher.decode()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="expected_reviews" for t in n.targets))
    assert ast.literal_eval(expected_reviews.value)==launch["reviewInputs"]
    route=copy_original(so/"existing-ubuntu-mac1-route-r3.json",od/"existing-ubuntu-mac1-route-r3.json","unchanged original strict SSH route")
    assert sha(route)=="5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4"
    json_proofs.append({"profile":profile,"file":"native-spec.json","allSemanticChanges":delta(oldspec,spec)})
    json_proofs.append({"profile":profile,"file":"root-allocation.template.json","allSemanticChanges":delta(json.loads(raw(so/"root-allocation.template.json")),alloc)})
    json_proofs.append({"profile":profile,"file":"launch-spec.template.json","allSemanticChanges":delta(json.loads(raw(so/"launch-spec.template.json")),launch)})
    assert {x["path"] for x in delta(oldspec,spec)}=={"/attempt","/control","/controllerSHA256","/work","/peers/1/agent_id"}
    for path,b in pending.items():
        if path.parent in (nd,od) and path.name!="existing-ubuntu-mac1-route-r3.json":
            for stale in [OLD_ENGINE,OLD_N.name,OLD_O.name]+[x[0] for x in pairs]:
                assert stale.encode() not in b,(path,"stale current binding",stale)
    summaries[profile]={"source":spec["source"],"attempt":spec["attempt"],"work":spec["work"],"control":spec["control"],
        "GCPSource":str(nd),"GCPTransport":str(od),"GCPExecutionDirectory":launch["gcpExecutionDirectory"],
        "controller":ident(nd/"run_original_anytypecore_baseline.py",native),"nativeSpec":ident(nd/"native-spec.json",ns),
        "outer":{name:ident(od/name,pending[od/name]) for name in hashes},
        "allocationTemplate":ident(od/"root-allocation.template.json",ar),"launchTemplate":ident(od/"launch-spec.template.json",lr),
        "expectedMethods":spec["expectedCases"],"originalBoundInputFiles":10,"unboundCandidateExtraInput":profile=="candidate",
        "candidateProfileMarker":profile=="candidate","actualAuthorization":False,"currentRootReviews":None,
        "currentExecutionBinding":None,"actualBaselineDisposition":None,"rawUnchangedNativeFunctions":len(of)-1,
        "all18LauncherFunctionsExact":True,"nativeOwnerAgent":NATIVE_AGENT,"nativeOwnerRun":NATIVE_RUN,
        "sourceEditorAgent":EDITOR,"sourceEditorRun":EDITOR_RUN,"MacStaged":False,"NativeExecuted":False}
assert len(pending)==42 and len(proofs)==42
granted_runtime={x["proposedNewPath"] for x in grant["exactRuntimeDestinations"]}
changed_paths={str(P(x["successor"]["path"])) for x in proofs if x["steps"]}
assert changed_paths==granted_runtime,(changed_paths^granted_runtime)
pkg=json.loads(raw(OLD_N/"baseline/inputs/original-package-inputs.json"))
bodies={x["path"]:x["content"].encode() for x in pkg["originalBodies"]};assert len(bodies)==68
fixture=pkg["newIdenticalFixture"];fb=fixture["content"].encode()
assert len(fb)==27334 and sha(fb)=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
assert len(re.findall(rb"^    func test[A-Za-z0-9_]+\(",fb,re.M))==10
candidate=pkg["candidateOnlyReplacement"];package_proofs=[]
for profile,total in (("baseline",150664),("candidate",150745)):
    rows=dict(bodies);rows[fixture["path"]]=fb
    if profile=="candidate":rows[candidate["path"]]=candidate["content"].encode()
    mapping=pkg[profile+"Files"];assert set(rows)==set(mapping) and len(rows)==69
    for name,b in rows.items():
        item=mapping[name];assert len(b)==item["bytes"] and sha(b)==item["sha256"] and blob(b)==item["gitBlob"] and item["gitMode"]=="100644",(profile,name)
    assert sum(map(len,rows.values()))==total
    package_proofs.append({"profile":profile,"source":pkg[profile],"wholeSourceFiles":69,"wholeSourceBytes":total,
        "allEmbeddedFullBodiesHashAndGitBlobExact":True,"fixture":{k:fixture[k] for k in ("path","bytes","sha256","gitBlob")}})
dep=json.loads(raw(OLD_N/"baseline/inputs/original-dependency-git-map.json"))
assert len(dep["consumedPins"])==3 and dep["trackedEntries"]==1028 and dep["regularFiles"]==1026 and dep["literalSymlinks"]==2
assert dep["originalAppPinEntries"]==80 and len(json.loads(raw(OLD_N/"baseline/inputs/original-App-Package.resolved"))["pins"])==80
membership=json.loads(raw(OLD_N/"baseline/inputs/original-target-membership.json"))
assert membership["newMethodCount"]==10 and len(membership["newMethods"])==10
for path,row in old_inventory.items():assert ident(path)==row,("protected old source changed",path)
for path in pending:assert not path.exists(),("Create-only control destination already exists",str(path))
for profile in ("baseline","candidate"):
    assert not (N/profile/"root-controller-source-review-r1.json").exists()
    assert not (O/profile/"root-whole-outer-source-review-r1.json").exists()
    assert not (O/profile/"root-allocation.json").exists()
# Create-only source writes follow complete construction, inverses and original input verification.
for path,b in sorted(pending.items()):write_new(path,b)
write_new(N/"allocated_owned_bytes.atomic-module-lock-r2.py",sampler)
write_new(N/"retained-author-source-r2.py.txt",old_author)
diffs=[]
for chain in proofs:
    if not chain["steps"]:continue
    src=P(chain["original"]["path"]);dst=P(chain["successor"]["path"])
    diff="".join(difflib.unified_diff(raw(src).decode().splitlines(keepends=True),raw(dst).decode().splitlines(keepends=True),
        fromfile=str(src),tofile=str(dst))).encode()
    path=N/"diffs"/(str(dst.relative_to(A))+".diff");write_new(path,diff);diffs.append(ident(path,diff))
for path,row in old_inventory.items():assert ident(path)==row,("protected old source changed after writes",path)
for chain in proofs:
    before=raw(chain["original"]["path"]);after=raw(chain["successor"]["path"])
    assert inverse(after,chain["steps"])==before
controls=[ident(p,b) for p,b in sorted(pending.items())]
freeze={"schema":"pinkha-atomic-current-engine-identity-source-successor-freeze/1","atUTC":NOW,
    "status":"SOURCE_IMPLEMENTED_FROZEN_UNBOUND_NO_MAC_NO_NATIVE","sourceEditor":{"agent":EDITOR,"run":EDITOR_RUN},
    "originalAtomicProductAndNativeOwnerRetained":grant["originalAtomicProductAndNativeOwnerRetained"],
    "conversation_id":CONVERSATION,"grant":ident(gp,gb),"branch":BRANCH,"expectedParent":PARENT,
    "parentSourceFreeze":ident(old_freeze_path,old_freeze_raw),"oldOriginalInventory":list(old_inventory.values()),
    "originalR1R2AllFilesRemainExact":True,"originalAuthorHelperProof":author_helper_proof,
    "sampler":{"original":ident(sampler_path,sampler),"successor":ident(N/"allocated_owned_bytes.atomic-module-lock-r2.py",sampler),"rawUnchanged":True,"root81807ConsumerAdaptationUnchanged":True},
    "wholeSourceInverses":proofs,"functionProofs":function_proofs,"validateControlsLiteralProofs":native_literal_proofs,
    "jsonSemanticChanges":json_proofs,"diffs":diffs,"allFrozenControls":controls,"frozenControlCount":len(controls),
    "frozenControlBytes":sum(x["bytes"] for x in controls),"profiles":summaries,"originalPackageProof":package_proofs,
    "originalDependencies":{"pins":3,"trackedEntries":1028,"regularFiles":1026,"literalSymlinks":2,"fullAppPins":80,
        "sourceMapSHA256":sha(raw(OLD_N/"baseline/inputs/original-dependency-git-map.json"))},
    "retainedSafety":{"all18LauncherFunctionsExactPerProfile":True,"allOtherOuterHelperBodiesExact":True,
        "rawUnchangedNativeFunctions":{"baseline":42,"candidate":43},"onlyValidateControlsChanged":True,
        "allResourceCeilingsAndTimeoutsOriginal":True,"allPythonNumericConstantsOriginal":True,
        "candidateActualBaselinePrerequisiteFunctionExact":True,"originalCandidateTrueMarkersAreInert":True,
        "currentReviewsExecutionBindingAndGrantsNullFalse":True,"engineSourceFloorMiB":[64,256],
        "allOldNonterminalLedgerObligationsStillAccounted":True,"HeadingHoldMiB":[2624,2304],
        "anyFutureEngineNativeRequiresFreshAtomicBinding":True,"noFalseCacheReuseOrOwnerRelease":True},
    "actualVerification":{"PythonASTParsed":True,"fullIndexedByteInversesVerified":True,"generatedRuntimeProgramsExecuted":0,
        "SwiftCommands":0,"XcodeCommands":0,"SSHCommands":0,"MacCommands":0,"NativeTests":0,"AppTests":0,"performanceClaims":False}}
fp=N/"whole-source-inverse-and-control-freeze-r1.json";write_new(fp,jb(freeze))
plan={"schema":"pinkha-atomic-current-engine-identity-source-plan/1","status":freeze["status"],
    "sourceEditor":freeze["sourceEditor"],"originalOwner":freeze["originalAtomicProductAndNativeOwnerRetained"],
    "sourceEditorBudgetMiB":[64,256],"nativeOwnerSourceBudgetMiB":[160,256],"newNativeAllocation":0,
    "wholeFreeze":ident(fp),"profiles":summaries,"frozenControlCount":len(controls),"frozenControlBytes":freeze["frozenControlBytes"],
    "originalPackage":package_proofs,"sourceScope":"Exact original Atomic10 current Engine identity successor only. Product523cfc/e1d56 and all10 fixtures unchanged.",
    "sourceDelta":"Exactly two oldEngine3f->currente5 literals and two fresh own control/attempt literals inside validate_controls per profile; six matching peer rows; top-level namespaces and dependent hashes only.",
    "originalMechanisms":"Other42/43 native functions, all18 launcher helpers, outer helpers, canonical accounting, numerical guards, sampler and candidate prerequisite exact.",
    "currentRootReviews":None,"executionBinding":None,"actualGrants":None,"MacStage":"NOT_RUN","NativeTests":"NOT_RUN",
    "futureGate":"New full Root and independent source reviews, exact public readback, current actual peer admission and separate one-use allocation.",
    "candidateGate":"Original true markers in candidate allocation and launch templates are inert; actual grant=false and accepted baseline disposition remains absent."}
for path in (N/"PLAN.json",O/"PLAN.json"):write_new(path,jb(plan))
readme="""# Original Atomic10 current Engine identity successor

This source-only successor updates the exact current Engine peer identity in the original Atomic10 acceptance controls. The product and Native owner remains PDF agent8af61d3d52e94198b2d2a0e250635bbb/runf4487ab8e6b34c8dabbdda5d676e76ed. Engine agent e5f3e53795564c35a8d9e0db3f7368b4/run3c33b21eeb3f4aae90058dc1f3074308 is the separately authorized source editor only.

Each validate_controls changes exactly two former Engine3f identity literals and two fresh own control/attempt literals. The six matching peer JSON rows use actual Enginee5. Other42 baseline functions,43 candidate functions and all18 launcher helpers remain raw-byte exact. All other outer helper bodies, the original c6761 Atomic sampler derived from Root81807, capacity, canonical accounting, numerical limits and candidate prerequisite remain unchanged. Fresh own top-level namespaces and mechanically dependent hashes retain the original implementation.

The Engine source floor stays64MiB/256MiB. Original Atomic source160MiB/256MiB and prospective Native2560MiB/2048MiB values remain unchanged; no Native allocation was issued. All nonterminal old and foreign ledger obligations remain accounted by the original capacity mechanism. Research2624/2304 is still held; any future Engine Native grant must be freshly bound before Atomic dispatch.

All69 original package files, ten identical AtomicStorage fixtures, three pins/1028 dependency entries and80 App pins are unchanged. Original baseline523cfc1622fa9b7ea749fb4b95b0f8f6d614e771 and candidatee1d56f2a1474cb486e1acd475670470fe6b7be5a remain the product references.

Complete indexed whole-file inverses cover all42 controls and unchanged inputs. Every generated Python source was statically parsed; all original package bodies were rechecked against their hashes and Git blobs. Thirteen original Atomic author helpers were reused byte-for-byte. All R1/R2 sources and reviews remain protected.

Current R3 controller/outer reviews and executionBinding remain null. Actual grants are false/null. Candidate true profile markers remain in both allocation and launch templates, while native resultPolicy candidateAuthorized remains false. Actual accepted-baseline-disposition.json remains null and physically absent. Historical R2 reviews are provenance, not current R3 execution approval.

No generated controller or launcher was executed. No Mac staging/read, SSH, Swift, Xcode, Native, App, performance or release result is claimed. New independent/Root whole-source reviews and separate actual admission/one-use allocation remain required.

See whole-source-inverse-and-control-freeze-r1.json, PLAN.json, the full diffs and accepted-r2-reviews-public-readback-r1.json for exact preserved evidence.
"""
write_new(N/"README.md",readme.encode())
pubfiles=[ident(p) for root in (N,O) for p in sorted(root.rglob("*")) if p.is_file()]
publication={"schema":"pinkha-atomic-current-engine-source-publication-inventory/1","atUTC":NOW,"branch":BRANCH,"expectedParent":PARENT,
    "docsPrefix":"docs/validation/20261207-next-atomic-storage-value-release/","relativeTo":str(A),"files":pubfiles,
    "fileCount":len(pubfiles),"bytes":sum(x["bytes"] for x in pubfiles),"runtimeSourceFrozen":True,"sourceOnly":True}
write_new(N/"publication-source-inventory-r1.json",jb(publication))
print(json.dumps({"status":freeze["status"],"freeze":ident(fp),"originalHelperCount":len(helper_names),
    "frozenControlCount":len(controls),"frozenControlBytes":freeze["frozenControlBytes"],"wholeInverseCount":len(proofs),
    "protectedOldFiles":len(old_inventory),"diffCount":len(diffs),"sourcePublicationFilesWithoutInventory":len(pubfiles),
    "sourcePublicationBytesWithoutInventory":publication["bytes"],"publicationInventory":ident(N/"publication-source-inventory-r1.json"),
    "profiles":{k:{"controller":v["controller"],"nativeSpec":v["nativeSpec"],"launcher":v["outer"]["gcp_launcher.py"],
        "attempt":v["attempt"],"work":v["work"],"control":v["control"]} for k,v in summaries.items()},
    "oldR1R2Unchanged":True,"MacCommands":0,"NativeCommands":0},sort_keys=True))
