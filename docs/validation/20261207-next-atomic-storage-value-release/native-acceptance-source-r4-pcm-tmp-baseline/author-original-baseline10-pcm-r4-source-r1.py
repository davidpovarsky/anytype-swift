#!/usr/bin/env python3
"""Fresh original Atomic10 baseline source author. Generated runtime remains unallocated."""
import ast,copy,datetime,difflib,hashlib,json,os,pathlib,re,socket,stat
P=pathlib.Path
B=P("/mnt/development/projects/evidence/pinkha-next-255b921a")
A=B/"atomic-storage-release-preclaim"
S=A/"sampler-pcm-integration-source-r1"
OLD_N=A/"native-acceptance-source-r3-current-engine-identity"
OLD_O=A/"native-outer-r3-current-engine-identity"
N=A/"native-acceptance-source-r4-pcm-tmp-baseline"
O=A/"native-outer-r4-pcm-tmp-baseline"
AGENT="agent-8af61d3d52e94198b2d2a0e250635bbb"
RUN="chat-f4487ab8e6b34c8dabbdda5d676e76ed"
ROOT="agent-47d24eb4e77347f6a89ad79ed46edd17"
ENGINE="agent-e5f3e53795564c35a8d9e0db3f7368b4"
RESEARCH="agent-30674a23edc04dc3b3771c6d255c64dd"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
BASELINE="523cfc1622fa9b7ea749fb4b95b0f8f6d614e771"
CANDIDATE="e1d56f2a1474cb486e1acd475670470fe6b7be5a"
BRANCH="codex/chatgpt-wave15-next-atomic-storage-value-release-20261207"
PARENT="b32453fb2b58ee94bb5a5d83ea25ddb5e921d8ba"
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


def numerical_constants(b):
    return [(type(x.value).__name__,x.value) for x in ast.walk(ast.parse(b.decode())) if isinstance(x,ast.Constant) and isinstance(x.value,(int,float,bool))]


grant_path=N/"root-original-baseline10-source-continuation-r1.json"
grant_raw=raw(grant_path)
assert len(grant_raw)==2994 and sha(grant_raw)=="11a8a576f569c650bdaa787b8742b7cb40b5b5df7117d01b22964a2d6d804459"
grant=json.loads(grant_raw)
assert grant["owner"]==AGENT and grant["task"]=="1221258535194862" and grant["candidateRemainsInert"] is True
assert grant["status"]=="ACCEPTED_ORIGINAL_SAMPLER_SOURCE_ONLY" and grant["resourceRelease"] is False
owner=json.loads(raw(N/"source-owner.json"))
assert owner["agent"]==AGENT and owner["run"]==RUN and owner["budgetMiB"]=={"sourceDisk":160,"sourceMemory":256,"newNative":0}
assert owner["MacActionsAuthorized"] is False and owner["NativeActionsAuthorized"] is False
assert raw(O/"source-owner.json")==raw(N/"source-owner.json")
assert sha(raw(N/"initial-ownership-intake-r1.json"))=="14bcebdaf3959bd729f6190337d00c4d255946269e17062289a3a388c694f919"
original_author=raw(OLD_N/"author-current-engine-identity-r1.py")
assert sha(original_author)=="7495071d912b9be30868a7e15692613e3675f0364b759a521f928b4102408fb5"
original_helpers=functions(original_author);new_helpers=functions(raw(__file__))
helper_names=["sha","blob","raw","ident","jb","write_new","functions","replace","inverse","derive","copy_original","present","delta","numerical_constants"]
assert all(original_helpers[k]==new_helpers[k] for k in helper_names)
helper_proof={"original":ident(OLD_N/"author-current-engine-identity-r1.py"),"new":ident(__file__),"rawExactHelpers":[{"name":k,"bytes":len(original_helpers[k]),"sha256":sha(original_helpers[k])} for k in helper_names]}
accepted_sampler=raw(S/"allocated_owned_bytes.atomic-pcm-tmp-r1.py")
assert len(accepted_sampler)==6593 and sha(accepted_sampler)=="897d73156bcd946f5148dd6da12d4dc02fef9e18e0447966b02922dd4a156972"
accepted_proof=raw(S/"complete-source-inverse-and-control-reuse-r1.json")
assert sha(accepted_proof)=="257f34d2c3fd9c777e7122fc0fe1576970cbb5ea14b4995555ebe5d6cc61ad06"
reused_controls=raw(S/"reused-original36-control-evidence-r1.json")
assert sha(reused_controls)=="2b5c6a3050514dccd76ca84c2d5db036613d4dcb86b5f853e4aebd7489683271"
cp=B/"core40-current-native-admission-r3-root/root-one-original-baseline40-grant-r3.json"
cb=raw(cp);assert len(cb)==5175 and sha(cb)=="0be85a855fe1f075f60dcfb2adb25f2197cabfb03e43d060e5b80cd3748c253d"
cg=json.loads(cb);assert cg["operator_agent_id"]==ENGINE
assert cg["nativeAllocationMiB"]=={"disk":2560,"memory":2048} and cg["sourceAllocationMiB"]=={"disk":64,"memory":256}
assert cg["heldPeersMiB"]["research"]=={"disk":2624,"memory":2304}
mp=B/"core40-current-native-admission-r4-root/actual-root-mac1-ownership-and-capacity-read-r4.json"
mb=raw(mp);assert len(mb)==664828 and sha(mb)=="2ee22d2d190f285faecef8fb758cd51934af272dc7846d57294244b980a8899d"
mr=json.loads(mb);assert mr["rootAgent"]==ROOT and mr["resourceRelease"] is False and mr["NativeInvocations"]==0
hold_proof={"enginePriorOneUseGrant":ident(cp,cb),"currentRootMacRead":ident(mp,mb),"rootContinuation":ident(grant_path,grant_raw),"authority":"Root explicitly directed both Engine2624/2304 and Research2624/2304 to remain conservatively bound; neither ended hold is released. The historical grant is provenance only and grants zero Atomic actions.","newAllocation":False,"resourceRelease":False}
old_freeze_path=OLD_N/"whole-source-inverse-and-control-freeze-r1.json"
old_freeze_raw=raw(old_freeze_path)
assert sha(old_freeze_raw)=="6077ff41aaebed9ac9258a4b519a01ca3e4042ac91d8bf77cc69a2d718fa5da2"
old_freeze=json.loads(old_freeze_raw)
binding_raw=raw(OLD_O/"root-review-binding-r1.json")
assert sha(binding_raw)=="c6324d11d452c3ab7898c7234d7601e537931f33e0f410eac59fa7f0bb12dbc7"
binding=json.loads(binding_raw)
protected={}
for row in binding["protectedBeforeAfterExact"]+old_freeze["allFrozenControls"]+old_freeze["oldOriginalInventory"]:
 q=ident(row["path"]);assert q["bytes"]==row["bytes"] and q["sha256"]==row["sha256"] and q["gitBlob"]==row.get("gitBlob",row.get("gitBlobSHA"));protected[q["path"]]=q
assert len(binding["protectedBeforeAfterExact"])==214 and len(old_freeze["allFrozenControls"])==42 and len(old_freeze["oldOriginalInventory"])==144
for profile,v in binding["profiles"].items():
 for key in ["allocation","launcher","launch"]:
  q=ident(v[key]["childPath"]);assert q["bytes"]==v[key]["childBytes"] and q["sha256"]==v[key]["childSHA256"];protected[q["path"]]=q
for root in (OLD_N,OLD_O,S):
 for q in sorted(root.rglob("*")):
  if q.is_file():protected[str(q)]=ident(q)
sn=OLD_N/"baseline";so=OLD_O/"baseline";nd=N/"baseline";od=O/"baseline"
old_native=raw(sn/"run_original_anytypecore_baseline.py")
assert sha(old_native)=="933113aaeb21a0146beae8af1b4f8c359f6c1f5b93ead559b5dae3487770a25a"
old_spec_raw=raw(sn/"native-spec.json");oldspec=json.loads(old_spec_raw)
assert sha(old_spec_raw)=="33782ec14c665088a63f3e6db5af6ddf539c8408b7ab81e789f201ab9652e4a6"
old_control=oldspec["control"];old_work=oldspec["work"];old_attempt=oldspec["attempt"]
new_control="/Users/m1/builds/pinkha-next-atomic-storage-controls-r4-pcm-tmp-255b921a-f4487ab8/native-baseline-r4-pcm-tmp"
new_work="/Users/m1/builds/pinkha-next-atomic-storage-baseline-r4-pcm-tmp-255b921a-f4487ab8"
new_attempt="baseline-r4-pcm-tmp-20261208-f4487ab8"
own_pairs=[(old_work,new_work,"fresh original-owner private workspace",None),
 (str(P(old_control).parent),str(P(new_control).parent),"fresh original-owner private controls root",None),
 (old_attempt,new_attempt,"fresh one-use original Atomic attempt",None),
 (P(old_control).name,P(new_control).name,"fresh original private control leaf",None)]
source_pairs=[(OLD_N.name,N.name,"fresh native source and current review namespace",None),(OLD_O.name,O.name,"fresh outer source and current review namespace",None)]
old_fn=functions(old_native);assert len(old_fn)==43 and sha(old_fn["allocated_owned_bytes"])=="c6761ff7a9474acf2219df40361779907eecb303ead595ed9663e58710e27d30"
native=derive(sn/"run_original_anytypecore_baseline.py",nd/"run_original_anytypecore_baseline.py",
 [(old_fn["allocated_owned_bytes"],accepted_sampler,"exact Root-accepted original Atomic PCM sampler",1)]+present(sn/"run_original_anytypecore_baseline.py",own_pairs),
 "original baseline10 controller; accepted sampler and two own validator literals only")
new_fn=functions(native);assert old_fn.keys()==new_fn.keys()
changed=[k for k in old_fn if old_fn[k]!=new_fn[k]]
assert set(changed)=={"allocated_owned_bytes","validate_controls"} and new_fn["allocated_owned_bytes"]==accepted_sampler
restore_validate=new_fn["validate_controls"].replace(new_control.encode(),old_control.encode()).replace(new_attempt.encode(),old_attempt.encode())
assert restore_validate==old_fn["validate_controls"]
assert numerical_constants(old_fn["validate_controls"])==numerical_constants(new_fn["validate_controls"])
assert all(old_fn[k]==new_fn[k] for k in old_fn if k not in changed)
native_function_proof={"total":43,"rawUnchanged":41,"changedFunctions":changed,"validateControlsOnlyTwoLiterals":[{"before":old_control,"after":new_control},{"before":old_attempt,"after":new_attempt}],"acceptedSamplerSHA256":sha(accepted_sampler),"allFunctions":[{"name":k,"oldSHA256":sha(old_fn[k]),"newSHA256":sha(new_fn[k]),"rawUnchanged":old_fn[k]==new_fn[k]} for k in old_fn]}
peers=copy.deepcopy(oldspec["peers"])
assert [x["label"] for x in peers]==["root","engine","research"]
assert peers[0]["agent_id"]==ROOT and peers[0]["diskBytes"]==peers[0]["memoryBytes"]==256*1024**2
assert peers[1]["agent_id"]==ENGINE and peers[2]["agent_id"]==RESEARCH
for q in peers[1:]:
 assert q["diskBytes"]==64*1024**2 and q["memoryBytes"]==256*1024**2
 q["diskBytes"]=2624*1024**2;q["memoryBytes"]=2304*1024**2
 q["note"]="Current conservative held envelope 2624MiB disk/2304MiB memory; Root-confirmed unreleased original phase, Engine grant0be85a85 and current Root host observation2ee22d2d. Original live ledger admission still applies; no release or new Native authority."
old_peer_block='  "peers": '+json.dumps(oldspec["peers"],ensure_ascii=False,sort_keys=True,indent=2).replace("\n","\n  ")+",\n"
new_peer_block='  "peers": '+json.dumps(peers,ensure_ascii=False,sort_keys=True,indent=2).replace("\n","\n  ")+",\n"
assert old_peer_block.encode() in old_spec_raw
nh=sha(native);old_nh=sha(old_native)
spec_pairs=present(sn/"native-spec.json",own_pairs)+[(old_nh,nh,"new exact controller hash",1),(old_peer_block,new_peer_block,"separate current conservative held-peer descriptors",1)]
ns=derive(sn/"native-spec.json",nd/"native-spec.json",spec_pairs,"original baseline native spec; fresh own identity, sampler hash and conservative held peers")
assert raw(so/"native-spec.json")==old_spec_raw
assert derive(so/"native-spec.json",od/"native-spec.json",spec_pairs,"byte-identical outer native spec")==ns
spec=json.loads(ns);nsh=sha(ns);old_nsh=sha(old_spec_raw)
assert spec["source"]==BASELINE and spec["candidateSourceNotAuthorized"]==CANDIDATE
assert spec["attempt"]==new_attempt and spec["control"]==new_control and spec["work"]==new_work
assert spec["executionBinding"] is None and all(v is None for v in spec["sourceReview"].values())
assert spec["methods"]==10 and spec["jobs"]==1 and spec["resultPolicy"]["candidateAuthorized"] is False
for k in ("dependencies","originalPackage","timeoutsSeconds","inputs","resultPolicy","lifecycle","routeSource","ownership","expectedCases"):
 assert spec[k]==oldspec[k],k
assert (spec["nativeDiskBytes"],spec["nativeMemoryBytes"],spec["sourceDiskBytes"],spec["sourceMemoryBytes"])==(2684354560,2147483648,167772160,268435456)
assert spec["peers"]==peers
assert {x["path"] for x in delta(oldspec,spec)}=={"/attempt","/control","/controllerSHA256","/work","/peers/1/diskBytes","/peers/1/memoryBytes","/peers/1/note","/peers/2/diskBytes","/peers/2/memoryBytes","/peers/2/note"}
for row in spec["inputs"]:
 assert row["sha256"] is not None
 data=copy_original(sn/"inputs"/row["path"],nd/"inputs"/row["path"],"unchanged complete original runtime input")
 assert len(data)==row["bytes"] and sha(data)==row["sha256"]
assert len(spec["inputs"])==10 and sum(x["bytes"] for x in spec["inputs"])==507411
hashes={};outer_proofs=[]
for name in ("remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
 old=raw(so/name)
 ps=present(so/name,own_pairs)+present(so/name,[(old_nh,nh,"new exact controller hash",1),(old_nsh,nsh,"new exact native spec hash",1)])
 data=derive(so/name,od/name,ps,"original outer source; own bindings and dependent hashes only")
 assert functions(old)==functions(data) and numerical_constants(old)==numerical_constants(data),(name,"runtime helper or numeric guard changed")
 outer_proofs.append({"file":name,"total":len(functions(old)),"rawUnchanged":len(functions(old)),"allFunctions":[{"name":k,"bytes":len(v),"sha256":sha(v)} for k,v in functions(old).items()]})
 hashes[name]=sha(data)
hash_changes=[(old_nh,nh,"new exact controller hash",1),(old_nsh,nsh,"new exact native spec hash",1)]
for name in ("remote_supervisor.py","control_bootstrap.py","read_native_closure.py","cancel_native.py"):
 hash_changes.append((sha(raw(so/name)),hashes[name],"new exact "+name+" hash",1))
old_controller_review="498e11a90572944705041bda027354e0ceea7d50093aa0c785bae628df35b8a4"
old_outer_review="1625878944639a64d85e8cb4c4abfda440f4f90325e3d0b7485505c299bced98"
old_launcher_path=so/"gcp_launcher.review-bound.py";old_launcher=raw(old_launcher_path)
assert sha(old_launcher)=="c5ed51515933bc4b3fff6fe1e3894d7cfea802f89d8688ebf47203f32e910e83"
launcher=derive(old_launcher_path,od/"gcp_launcher.py",
 present(old_launcher_path,own_pairs)+present(old_launcher_path,source_pairs)+hash_changes+
 [(repr(old_controller_review),"None","new R4 controller review remains UNBOUND",1),(repr(old_outer_review),"None","new R4 whole-outer review remains UNBOUND",1)],
 "original current reviewed GCP launcher; fresh binding graph and two new unbound reviews")
assert functions(launcher)==functions(old_launcher) and len(functions(launcher))==18
assert numerical_constants(launcher)==numerical_constants(old_launcher)
hashes["gcp_launcher.py"]=sha(launcher)
outer_proofs.append({"file":"gcp_launcher.py","total":18,"rawUnchanged":18,"allFunctions":[{"name":k,"bytes":len(v),"sha256":sha(v)} for k,v in functions(launcher).items()]})
old_allocation_path=so/"root-allocation.review-bound.template.json";old_allocation=raw(old_allocation_path)
allocation_changes=[(old_nh,nh,"new exact controller hash",1),(old_nsh,nsh,"new exact native spec hash",1),(sha(raw(so/"remote_supervisor.py")),hashes["remote_supervisor.py"],"new exact supervisor hash",1),(json.dumps(old_controller_review),"null","new R4 source review UNBOUND; no historical approval reuse",1)]
ar=derive(old_allocation_path,od/"root-allocation.template.json",present(old_allocation_path,own_pairs)+allocation_changes,"inert original baseline allocation template")
alloc=json.loads(ar)
assert alloc["authorized"] is False and alloc["candidateAuthorized"] is False
assert alloc["rootAuthorizationReference"] is None and alloc["rootSourceReviewSHA256"] is None
assert alloc["agent_id"]==AGENT and alloc["run"]==RUN
assert (alloc["nativeDiskBytes"],alloc["nativeMemoryBytes"])==(2684354560,2147483648)
old_launch_path=so/"launch-spec.review-bound.template.json";old_launch=raw(old_launch_path)
launch_hashes=hash_changes+[(sha(old_launcher),hashes["gcp_launcher.py"],"new exact launcher hash",1),(sha(old_allocation),sha(ar),"new exact inert allocation template hash",1)]
lr=derive(old_launch_path,od/"launch-spec.template.json",
 present(old_launch_path,own_pairs)+present(old_launch_path,source_pairs)+launch_hashes+
 [(old_peer_block,new_peer_block,"current conservative held-peer descriptors agree with native spec",1),
 (json.dumps(old_controller_review),"null","new R4 controller review UNBOUND in both exact fields",2),
 (json.dumps(old_outer_review),"null","new R4 outer review UNBOUND",1)],
 "original baseline launch template; complete current binding graph, never authorization")
launch=json.loads(lr)
assert launch["nativeAllocation"] is False and launch["candidateAuthorized"] is False
assert launch["agent_id"]==AGENT and launch["run"]==RUN
for k in ("executionBinding","rootAuthorizationReference","rootSourceReviewSHA256"):assert launch[k] is None
assert launch["allocationSHA256"]==sha(ar) and launch["peers"]==spec["peers"]
assert launch["reviewInputs"]["controller"]=={"path":str(nd/"root-controller-source-review-r1.json"),"sha256":None}
assert launch["reviewInputs"]["whole-new-outer-review"]=={"path":str(od/"root-whole-outer-source-review-r1.json"),"sha256":None}
assert launch["reviewInputs"]["atomic-product-fixture"]["sha256"]=="4c9c9878a0f89c6664683814a643b855f5ccd21c5154b048f066f357d0136bdc"
expected_reviews_node=next(n for n in ast.parse(launcher.decode()).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="expected_reviews" for t in n.targets))
assert ast.literal_eval(expected_reviews_node.value)==launch["reviewInputs"] and len(launch["reviewInputs"])==8
review_inputs=[]
for label,row in launch["reviewInputs"].items():
 if row["sha256"] is None:
  assert label in ("controller","whole-new-outer-review") and not os.path.lexists(row["path"])
  continue
 b=raw(row["path"]);assert sha(b)==row["sha256"];review_inputs.append({"label":label,**ident(row["path"],b)})
assert len(review_inputs)==6
route=copy_original(so/"existing-ubuntu-mac1-route-r3.json",od/"existing-ubuntu-mac1-route-r3.json","unchanged original strict SSH route")
assert sha(route)=="5ba9690482f939e520bf5a03bb172ff6c5772441ad7aaa91d5035a6c8a0ad3b4"
assert len(pending)==len(proofs)==21
for path,b in pending.items():
 if path.parent in (nd,od) and path.name!="existing-ubuntu-mac1-route-r3.json":
  for old in [OLD_N.name,OLD_O.name,old_work,old_attempt,str(P(old_control).parent),P(old_control).name,old_controller_review,old_outer_review]:
   assert old.encode() not in b,(str(path),"stale executable binding",old)
pkg=json.loads(raw(sn/"inputs/original-package-inputs.json"))
bodies={x["path"]:x["content"].encode() for x in pkg["originalBodies"]};assert len(bodies)==68
fixture=pkg["newIdenticalFixture"];fb=fixture["content"].encode()
assert len(fb)==27334 and sha(fb)=="a95fa6ba97b995b37886c1f3f21af439f0e587ea5c220937fa5b4471a65c5946"
methods=sorted(re.findall(rb"^    func (test[A-Za-z0-9_]+)\(",fb,re.M));assert len(methods)==10
bodies[fixture["path"]]=fb;assert len(bodies)==69 and set(bodies)==set(pkg["baselineFiles"])
package_rows=[]
for name,b in sorted(bodies.items()):
 row=pkg["baselineFiles"][name];assert len(b)==row["bytes"] and sha(b)==row["sha256"] and blob(b)==row["gitBlob"] and row["gitMode"]=="100644"
 package_rows.append({"path":name,"bytes":len(b),"sha256":sha(b),"gitBlob":blob(b)})
assert sum(x["bytes"] for x in package_rows)==150664
dep=json.loads(raw(sn/"inputs/original-dependency-git-map.json"));app=json.loads(raw(sn/"inputs/original-App-Package.resolved"))
assert dep["trackedEntries"]==1028 and dep["regularFiles"]==1026 and dep["literalSymlinks"]==2 and len(dep["consumedPins"])==3 and dep["originalAppPinEntries"]==len(app["pins"])==80
candidate_spec=json.loads(raw(OLD_N/"candidate/native-spec.json"))
assert candidate_spec["baselinePrerequisite"] is None and candidate_spec["resultPolicy"]["candidateAuthorized"] is False
assert not os.path.lexists(OLD_N/"candidate/inputs/accepted-baseline-disposition.json")
for path,row in protected.items():assert ident(path)==row,("protected original changed before new source writes",path)
for path in pending:assert not os.path.lexists(path),("create-only source collision",str(path))
for path in [nd/"root-controller-source-review-r1.json",od/"root-whole-outer-source-review-r1.json",od/"root-allocation.json",od/"launch-spec.json",P(launch["gcpExecutionDirectory"])]:
 assert not os.path.lexists(path),("not allocated/executed",str(path))
# All construction, complete inverses, original helpers and inputs have passed before create-only writes.
for path,b in sorted(pending.items()):write_new(path,b)
write_new(N/"allocated_owned_bytes.atomic-pcm-tmp-r1.py",accepted_sampler)
diffs=[]
for chain in proofs:
 if not chain["steps"]:continue
 src=P(chain["original"]["path"]);dst=P(chain["successor"]["path"])
 data="".join(difflib.unified_diff(raw(src).decode().splitlines(True),raw(dst).decode().splitlines(True),fromfile=str(src),tofile=str(dst))).encode()
 q=N/"diffs"/(str(dst.relative_to(A))+".diff");write_new(q,data);diffs.append(ident(q,data))
for path,row in protected.items():assert ident(path)==row,("protected original changed after new source writes",path)
for chain in proofs:
 assert inverse(raw(chain["successor"]["path"]),chain["steps"])==raw(chain["original"]["path"])
controls=[ident(p,b) for p,b in sorted(pending.items())]
freeze={"schema":"pinkha.original-atomic-baseline10-r4-pcm-held-peers-source-freeze/1","atUTC":NOW,"status":"SOURCE_IMPLEMENTED_UNBOUND_NO_MAC_NO_NATIVE",
 "agent":AGENT,"run":RUN,"conversation":CONVERSATION,"task":"1221258535194862","branch":BRANCH,"expectedParent":PARENT,
 "originalProductAndNativeOwnerRetained":True,"grant":ident(grant_path,grant_raw),"freshOwnership":ident(N/"initial-ownership-intake-r1.json"),
 "originalAuthorHelpers":helper_proof,"acceptedSampler":{"source":ident(S/"allocated_owned_bytes.atomic-pcm-tmp-r1.py"),"new":ident(N/"allocated_owned_bytes.atomic-pcm-tmp-r1.py"),"completePriorProof":ident(S/"complete-source-inverse-and-control-reuse-r1.json"),"acceptedRoot":ident(grant_path),"reused36Controls":ident(S/"reused-original36-control-evidence-r1.json"),"newControlsExecuted":0},
 "parentFreeze":ident(old_freeze_path,old_freeze_raw),"parentReviewBinding":ident(OLD_O/"root-review-binding-r1.json",binding_raw),
 "allProtectedOriginalsUnchanged":list(protected.values()),"protectedOriginalCount":len(protected),
 "currentPeers":{"historicalR3RowsPreserved":oldspec["peers"],"newR4Rows":peers,"proof":hold_proof,"sourceOnlyNeverCurrentNativeAdmission":True},
 "wholeSourceInverses":proofs,"allFrozenControls":controls,"frozenControlCount":21,"frozenControlBytes":sum(x["bytes"] for x in controls),"diffs":diffs,
 "nativeFunctions":native_function_proof,"outerFunctions":outer_proofs,
 "jsonSemanticChanges":{"native-spec.json":delta(oldspec,spec),"root-allocation.template.json":delta(json.loads(old_allocation),alloc),"launch-spec.template.json":delta(json.loads(old_launch),launch)},
 "profile":{"cohort":"baseline","source":BASELINE,"candidateSourceNotAuthorized":CANDIDATE,"attempt":new_attempt,"control":new_control,"work":new_work,"GCPExecutionDirectory":launch["gcpExecutionDirectory"],
 "controller":ident(nd/"run_original_anytypecore_baseline.py",native),"nativeSpec":ident(nd/"native-spec.json",ns),"outer":{name:ident(od/name,pending[od/name]) for name in hashes},
 "allocationTemplate":ident(od/"root-allocation.template.json",ar),"launchTemplate":ident(od/"launch-spec.template.json",lr),"expectedCases":spec["expectedCases"],"boundReviewInputs":review_inputs,"currentControllerReview":None,"currentOuterReview":None,"executionBinding":None,"actualAuthorization":False,"nativeAllocation":False},
 "originalPackage":{"sourceFiles":69,"bytes":150664,"fullRows":package_rows,"fixture":{k:fixture[k] for k in ("path","bytes","sha256","gitBlob")},"methods":[x.decode() for x in methods],"pins":3,"dependencyEntries":1028,"appPins":80},
 "safety":{"other41NativeFunctionsExact":True,"validateControlsOnlyOwnControlAndAttempt":True,"all18LauncherHelpersExact":True,"allOtherOuterHelperBodiesExact":True,"allNativeResourceCeilingsTimeoutsAndSourceBudgetsOriginal":True,"originalCapacityCanonicalLedgerAndUnknownLeaseGuardsExact":True,"bothHeldPeersRaisedTo2624_2304WithoutRelease":True,"rootControllerAndOuterReviewsUnboundNotHistoricalReuse":True,"originalProductReviewRetained":True,"candidateOriginalSourcesUnchangedAndGated":True,"noMacStageOrSourceCacheReuse":True},
 "actualVerification":{"PythonAST":True,"completeIndexedByteInverses":True,"generatedRuntimeProgramsExecuted":0,"newGCPControls":0,"SSHCommands":0,"MacCommands":0,"SwiftCommands":0,"XcodeCommands":0,"NativeMethods":0,"resourceRelease":False}}
fp=N/"whole-source-inverse-and-control-freeze-r1.json";write_new(fp,jb(freeze))
plan={"schema":"pinkha.original-atomic-baseline10-r4-source-plan/1","status":freeze["status"],"agent":AGENT,"run":RUN,"sourceBudgetMiB":[160,256],"NativeAllocated":False,
 "sourceContinuation":ident(grant_path),"completeFreeze":ident(fp),"profile":freeze["profile"],"heldPeerFloorsMiB":{"engine":[2624,2304],"research":[2624,2304],"root":[256,256]},
 "authoritativeCurrentAdmission":"Still required immediately before any later Root-authorized Native; preserved original capacity() and canonical ledger logic are unchanged.",
 "sourceScope":"Fresh original Atomic10 baseline source only. Accepted sampler plus exactly two own validate_controls literals, top-level own paths, strictly dependent hashes, two new current reviews UNBOUND and conservative retained peer rows.",
 "candidate":"All original candidate product/controls untouched; no actual qualified baseline disposition or candidate grant.",
 "next":"Complete fixed-public readback and Root source review, then separately allocated live admission and one-use original baseline grant. No generated runtime executed."}
for path in (N/"PLAN.json",O/"PLAN.json"):write_new(path,jb(plan))
text="""# Original Atomic10 baseline R4: PCM temporary-file sampler and held peers

This fresh source-only continuation reuses the original Atomic baseline controller and all original transport, supervisor, bootstrap, cancellation and closure mechanisms. The accepted Atomic PCM sampler is consumed exactly. The same original baseline product523cfc and ten-method fixture are retained.

Only allocated_owned_bytes and two own control/attempt literals in validate_controls change within native functions. The other41 functions are byte-identical. All18 GCP launcher helpers and every other outer helper are byte-identical; original deadlines, process ownership, reaping, canonical ledger admission, unknown-resource gates and private-source/cache checks remain exact.

The current Engine and Research descriptors each conservatively retain2624MiB disk/2304MiB memory. Root's prior exact Engine native grant0be85a85 and current host observation2ee22d2d remain provenance, with no released hold or new Atomic permission. Historical R3 peer rows are preserved in the full inverse. Root remains256/256; original prospective Atomic native2560/2048 and source160/256 ceilings are unchanged.

Current R4 controller and whole-outer source reviews are UNBOUND. The unchanged product/ten-fixture Root review4c9c remains bound; prior R3 controller/outer approvals are not reused for this new code. Actual root authorization and executionBinding remain null, nativeAllocation and authorized remainfalse, and the candidate is untouched and gated by an actual qualified baseline.

All69 original package bodies, ten identical fixtures, three pins/1028 dependency entries and80 App pins are rechecked in full. The existing36 accepted sampler GCP controls are reused through Root11a8's exact Atomic mapping; no duplicate suite or new runtime process is executed.

No Mac query/staging, SSH, Swift, Xcode, Native, App or performance result is claimed. The original runtime will need fresh exact review/hash binding, actual current host/owner/capacity admission and a separate one-use Root grant. These source templates are not permission to dispatch. No cache, file, process, lease, old failure or other owner's allocation is released.
"""
write_new(N/"README.md",text.encode())
pubfiles=[ident(p) for root in (N,O) for p in sorted(root.rglob("*")) if p.is_file()]
publication={"schema":"pinkha.original-atomic-baseline10-r4-publication-source-inventory/1","atUTC":NOW,"branch":BRANCH,"expectedParent":PARENT,"docsPrefix":"docs/validation/20261207-next-atomic-storage-value-release/","relativeTo":str(A),"files":pubfiles,"fileCount":len(pubfiles),"bytes":sum(x["bytes"] for x in pubfiles),"sourceOnly":True,"runtimeFrozen":True}
write_new(N/"publication-source-inventory-r1.json",jb(publication))
print(json.dumps({"status":freeze["status"],"freeze":ident(fp),"functionChanges":changed,"otherNativeFunctionsExact":41,"outerFunctionGroups":outer_proofs,
 "controls":21,"controlBytes":freeze["frozenControlBytes"],"protectedOriginals":len(protected),"completeInverseChains":len(proofs),
 "publicationFilesWithoutInventory":len(pubfiles),"publicationBytesWithoutInventory":publication["bytes"],"profile":{k:freeze["profile"][k] for k in ("attempt","control","work","controller","nativeSpec","allocationTemplate","launchTemplate")},
 "MacActions":0,"NativeActions":0,"newControlsExecuted":0},ensure_ascii=False))
