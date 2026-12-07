#!/usr/bin/env python3
"""One allocated SpaceRecency normal source merge. No compiler/generator/cache."""
import datetime,fcntl,hashlib,json,os,re,resource,shutil,signal,socket,stat,subprocess,sys,time,traceback
from pathlib import Path as P

GIB,MIB=1024**3,1024**2
AGENT="agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION="conv-255b921ab603498188a57fe1ea49dfdb"
RUN="chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT="agent-47d24eb4e77347f6a89ad79ed46edd17"
WORK=P("/Users/m1/builds/pinkha-next-space-recency-255b921a")
repo=WORK/"source"
UP=P("/Users/m1/builds/pinkha-next-255b921a/color-cohort")
COMMON=P("/Users/m1/builds/pinkha-next-255b921a/repository.git")
ROOT_REF="144d1816a51dbe0bf69dda606e175b1fd51f2b11"
PRODUCT="Anytype/Sources/ServiceLayer/SpaceRecency/SpaceRecencyStorage.swift"
FIXTURE="AnyTypeTests/Services/SpaceRecencyStorageTests.swift"
DOC="docs/validation/20261206-next-space-recency"
APP_PIN="Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
STATE=P("/Users/m1/.local/state/mac-storage")
DEV="/Applications/Xcode.app/Contents/Developer"
OWN_DISK,OWN_MEMORY=64*MIB,256*MIB
assert sys.platform=="darwin" and os.getuid()==os.geteuid()==501
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04"
assert re.fullmatch("[a-f0-9]{64}",EXECUTED_SOURCE_SHA256)
assert not os.path.lexists(WORK),"New exclusive SpaceRecency source workspace required"
for p in [P("/Users/m1/builds"),UP,COMMON,COMMON/"objects"]:
 assert p.is_dir() and not p.is_symlink() and p.resolve()==p and p.stat().st_uid==501
assert hashlib.sha256(P("/Users/m1/AGENTS.md").read_bytes()).hexdigest()=="5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc"
try:builds_policy=P("/Users/m1/builds/AGENTS.md").read_bytes()
except FileNotFoundError:builds_policy=None
if builds_policy is not None:
 assert hashlib.sha256(builds_policy).hexdigest()=="a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76"
assert shutil.disk_usage("/System/Volumes/Data").free>OWN_DISK+4*GIB
WORK.mkdir(mode=0o700)
(WORK/"evidence").mkdir(mode=0o700)
phase=WORK/"evidence/source-merge-r1";phase.mkdir(mode=0o700)
START=time.monotonic();DEADLINE=START+600;HARD_DEADLINE=START+690
finalizing=False
env=dict(os.environ,DEVELOPER_DIR=DEV,LC_ALL="C",GIT_OPTIONAL_LOCKS="0",GIT_TERMINAL_PROMPT="0")
children=[];retired={};locks=[];lease=None
leasepath=STATE/"leases/pinkha-next-space-recency-255b921a-source-merge-r1.json"
assert not os.path.lexists(leasepath)
r={"schema":"pinkha-space-recency-source-merge/1","agent_id":AGENT,
 "conversation_id":CONVERSATION,"run":RUN,"controller_sha256":EXECUTED_SOURCE_SHA256,
 "pid":os.getpid(),"status":"PREFLIGHT","commands":[],"compiler":False,"generator":False,
 "nativeTests":0,"cacheMutation":False,"wrapperMemoryReserveBytes":24*MIB,"budget":{"diskBytes":OWN_DISK,"memoryBytes":OWN_MEMORY},
 "rootExpected":ROOT_REF,"branches":[]}
spec={"peers":[
 {"agent_id":ROOT_AGENT,"conversation_id":CONVERSATION,"diskBytes":256*MIB,"memoryBytes":256*MIB},
 {"agent_id":"agent-30674a23edc04dc3b3771c6d255c64dd","conversation_id":CONVERSATION,"diskBytes":512*MIB,"memoryBytes":1536*MIB},
 {"agent_id":"agent-ebb7b5e133444fe2b05edab1e3730b6d","conversation_id":CONVERSATION,"diskBytes":160*MIB,"memoryBytes":256*MIB}]}
exit_code=125
root_before=None

def now():
    return datetime.datetime.now(datetime.timezone.utc).isoformat()

def remaining(cap=2100):
    deadline = HARD_DEADLINE if finalizing else DEADLINE
    left = deadline-time.monotonic()
    assert left > 0, "Finite overall component deadline"
    return max(0.01,min(float(cap),left))

def sha(path):
    h=hashlib.sha256()
    with P(path).open("rb") as f:
        for chunk in iter(lambda:f.read(MIB),b""):
            remaining(); h.update(chunk)
    return h.hexdigest()

def put(path,value):
    path=P(path); tmp=path.with_name(path.name+".next-"+str(os.getpid()))
    with tmp.open("x") as f:
        json.dump(value,f,indent=2,sort_keys=True); f.write("\n")
        f.flush(); os.fsync(f.fileno())
    os.replace(tmp,path)

def save():
    put(phase/"receipt.json",r)

def lease_save():
    if lease is not None:
        put(leasepath,lease)

def absent(pid, group=False):
    try:
        (os.killpg if group else os.kill)(pid,0); return False
    except ProcessLookupError:
        return True
    except PermissionError:
        return False

def retire(label,p,observation):
    if observation["parentReaped"] and observation["pidAbsent"] and observation["groupAbsent"]:
        retired.setdefault(id(p),{**observation,"label":label,"identityRetiredAt":now(),
                                  "futureSignalAuthority":False})

def closure(label,p):
    historical=retired.get(id(p))
    if historical is not None:
        return {**historical,"historicallyClosed":True,
                "currentNumericObservation":{"pidAbsent":absent(p.pid),
                   "groupAbsent":absent(p.pid,True),"reacquiresOwnership":False}}
    value={"label":label,"pid":p.pid,"pgid":p.pid,"exit":p.poll(),
           "parentReaped":p.poll() is not None,"pidAbsent":absent(p.pid),
           "groupAbsent":absent(p.pid,True)}
    retire(label,p,value)
    return value

def stop_owned(p):
    if id(p) in retired:
        return {"identityAlreadyRetired":True,"signals":[],
                "historicalClosure":retired[id(p)]}
    actions=[]
    # Never signal a reused numeric group after ownership was retired. If its
    # original parent has already reaped without closure, keep the allocation
    # pending instead of inventing signal authority over an unverified member.
    for sig,grace in [(signal.SIGTERM,10),(signal.SIGKILL,10)]:
        if p.poll() is not None:
            break
        try:
            os.killpg(p.pid,sig); actions.append(int(sig))
        except ProcessLookupError:
            break
        try:
            p.wait(timeout=remaining(grace))
        except subprocess.TimeoutExpired:
            pass
    return {"signals":actions,"exit":p.poll(),"pidAbsent":absent(p.pid),
            "groupAbsent":absent(p.pid,True)}

def command(label,argv,limit=30,cwd=None):
    assert re.fullmatch("[a-z0-9-]+",label)
    out,err=phase/(label+".stdout"),phase/(label+".stderr")
    row={"label":label,"argv":argv,"cwd":str(cwd or phase),"started":now(),
         "timeoutSeconds":remaining(limit)}
    r["commands"].append(row); save()
    p=None
    with out.open("xb") as of,err.open("xb") as ef:
        try:
            previous_mask=signal.pthread_sigmask(signal.SIG_BLOCK,
                {signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM})
            try:
                envelope=("import json,os,signal,sys; "
                    "signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1]))); "
                    "argv=json.loads(sys.argv[2]); os.execvpe(argv[0],argv,os.environ)")
                launch=[sys.executable,"-c",envelope,
                        json.dumps(sorted(int(x) for x in previous_mask)),json.dumps(argv)]
                p=subprocess.Popen(launch,cwd=cwd or phase,env=env,stdout=of,stderr=ef,
                                   start_new_session=True)
                children.append((label,p))
                row.update(pid=p.pid,pgid=p.pid,exactOriginalArgvExecSamePID=True,
                           launchMaskRestoredBeforeOriginalExec=True)
                if lease is not None:
                    lease.setdefault("owned_children",[]).append({"phase":label,"pid":p.pid,"pgid":p.pid})
                    lease["child_pid"]=p.pid; lease["phase"]=label; lease_save()
                save()
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK,previous_mask)
            p.wait(timeout=remaining(limit))
        except BaseException as error:
            row["interruption"]=repr(error)
            if p is not None:
                row["cleanup"]=stop_owned(p)
            raise
        finally:
            if p is not None:
                row.update(closure(label,p)); row["finished"]=now(); save()
    row.update(stdoutBytes=out.stat().st_size,stderrBytes=err.stat().st_size,
               stdoutSHA256=sha(out),stderrSHA256=sha(err))
    save()
    assert id(p) in retired, "CLOSURE_PENDING: actual original command group"
    if lease is not None:
        lease.pop("child_pid",None); lease_save()
    return row,out,err

read_number=0

def run(argv,limit=30,cwd=None):
    global read_number
    read_number+=1
    row,out,err=command("read-"+str(read_number),argv,limit,cwd)
    assert row["exit"] == 0, {"argv":argv,"exit":row["exit"],"stderr":str(err)}
    assert out.stat().st_size <= 16*MIB and err.stat().st_size <= MIB
    return out.read_text().strip()

def acquire(path):
    path=P(path)
    if os.path.lexists(path):
        s=path.lstat()
        assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink()
    fd=os.open(str(path),os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    f=os.fdopen(fd,"a+"); fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    locks.append(f)
    return str(path)

def regular(path,maximum=16*MIB):
    path=P(path); s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and not path.is_symlink() and s.st_uid==501
    assert path.resolve()==path and s.st_size<=maximum
    return path.read_bytes()

def import_exact(path,expected,name):
    assert sha(path)==expected
    code=regular(path)
    namespace={"__name__":name,"__file__":str(path)}
    exec(compile(code,str(path),"exec"),namespace)
    return namespace

def amount(v,keys):
    values=[v[k] for k in keys if k in v and v[k] is not None]
    assert all(type(x) is int and x>=0 for x in values), "Invalid resource alias"
    return max(values) if values else None

def capacity(label):
    live=[]; terminal=[]
    disk_keys=["estimate_incremental_bytes","diskBudgetBytes","incremental_bytes",
               "estimatedIncrementalBytes","estimated_incremental_bytes"]
    memory_keys=["estimate_memory_bytes","estimate_incremental_memory_bytes","memoryBudgetBytes",
                 "memory_bytes","ram_bytes","estimatedMemoryBytes","estimated_memory_bytes"]
    for path in sorted((STATE/"leases").glob("*.json")):
        if path==leasepath: continue
        st=path.lstat()
        assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_size<=16*MIB
        raw=path.read_bytes(); v=json.loads(raw); assert isinstance(v,dict)
        identity={"path":str(path),"sha256":hashlib.sha256(raw).hexdigest()}
        classification=accounting["classify_resource_phase"](v,path,identity["sha256"])
        if classification["terminal"]:
            terminal.append({**identity,"classification":classification,"record":v}); continue
        disk=amount(v,disk_keys); memory=amount(v,memory_keys)
        device_only=(v.get("schema")=="cherri-app109-owned-device-reservation/1"
            and v.get("exclusiveDeviceScope") is True
            and v.get("uuid")=="FA7778D8-CC73-45AA-9385-C31E2073E312"
            and v.get("runtime")=="com.apple.CoreSimulator.SimRuntime.iOS-27-2"
            and v.get("workspace")=="/Users/m1/builds/cherri-complete202-final-20261202-01/source")
        live.append({**identity,"classification":classification,"record":v,"disk":disk,"memory":memory,
            "deviceOnly":device_only,"unknownDisk":disk is None,"unknownMemory":memory is None,
            "deviceOwnershipReleased":False,"ourCatalystDestinationUsesReservedSimulator":False})
        assert disk is not None or device_only, "NO_DISPATCH: unresolved live allocation disk"
        assert not (str(v.get("workspace","")) in [str(repo),str(WORK/"component")]
                    and v.get("agent_id")!=AGENT), "Other workspace owner remains"
    disk=sum(x["disk"] or 0 for x in live)
    memory=sum(x["memory"] or 0 for x in live)
    peers=[]
    for peer in spec["peers"]:
        matches=[x for x in live if x["record"].get("agent_id")==peer["agent_id"]
                 and x["record"].get("conversation_id")==CONVERSATION]
        d=max(0,peer["diskBytes"]-sum(x["disk"] or 0 for x in matches))
        m=max(0,peer["memoryBytes"]-sum(x["memory"] or 0 for x in matches))
        disk+=d; memory+=m
        peers.append({**peer,"additionalDisk":d,"additionalMemory":m})
    pressure=run(["/usr/bin/memory_pressure","-Q"])
    match=re.search(r"System-wide memory free percentage:\s*(\d+(?:\.\d+)?)%",pressure)
    assert match
    physical=int(run(["/usr/sbin/sysctl","-n","hw.memsize"]))
    available=int(physical*float(match.group(1))/100)
    observed={"at":now(),"liveAllocations":live,"terminalFinitePhases":terminal,"peers":peers,
        "freeDisk":shutil.disk_usage("/System/Volumes/Data").free,
        "availableMemoryEstimate":available,"memoryPressure":pressure,"physicalMemory":physical,
        "requiredDisk":OWN_DISK+4*GIB+disk,"requiredMemory":OWN_MEMORY+2*GIB+memory,
        "ownIncrementalDisk":OWN_DISK,"ownMemory":OWN_MEMORY,"sharedOSDisk":4*GIB,
        "dynamicOSMemory":2*GIB,"processCountsAreDiagnosticOnly":True,
        "unknownMemory":"Kept explicit; measured availability and every positive explicit future forecast apply.",
        "ownershipAndDeviceObligationsReleased":False}
    r[label]=observed; save()
    assert observed["freeDisk"]>observed["requiredDisk"], "NO_DISPATCH: actual component disk does not fit"
    assert available>observed["requiredMemory"], "NO_DISPATCH: actual component memory does not fit"

def interrupted(signum,frame):
    if finalizing:
        r.setdefault("signalsDuringCleanup",[]).append({"signal":signum,"at":now()})
        return
    raise RuntimeError("Owned component interrupted by signal "+str(signum))

def root_git(*args):
 return run(["git","--no-lazy-fetch","-C",str(UP),*args],30)

def own_git(*args,limit=90):
 return run(["git","-C",str(repo),*args],limit)

def root_snapshot():
 head=root_git("rev-parse","HEAD")
 assert head==ROOT_REF,"Qualified root changed; preserve and stop"
 assert root_git("rev-parse","--git-common-dir")==str(COMMON)
 gd=P(root_git("rev-parse","--absolute-git-dir"))
 assert gd==COMMON/"worktrees/color-cohort" and gd.resolve()==gd
 index=gd/"index";config=COMMON/"config"
 return {"head":head,"status":root_git("status","--porcelain=v1","-z","--untracked-files=all"),
  "diffSHA256":hashlib.sha256(root_git("diff","--binary").encode()).hexdigest(),
  "cachedDiffSHA256":hashlib.sha256(root_git("diff","--cached","--binary").encode()).hexdigest(),
  "indexSHA256":sha(index),"commonConfigSHA256":sha(config),
  "refsSHA256":hashlib.sha256(root_git("show-ref").encode()).hexdigest(),
  "appPin":{"present":(UP/APP_PIN).is_file(),"sha256":sha(UP/APP_PIN) if (UP/APP_PIN).is_file() else None}}

def validate_tree(head,product_blob):
 assert own_git("rev-parse",head+":"+PRODUCT)==product_blob
 assert own_git("rev-parse",head+":"+FIXTURE)=="d684d6f7c3326057c81dacdd4e7a73321f4c1502"
 changed=own_git("diff","--name-only",ROOT_REF,head).splitlines()
 assert changed and all(p in [PRODUCT,FIXTURE] or p.startswith(DOC+"/") for p in changed),changed
 identity=json.loads(regular(repo/DOC/"original-module-identity.json"))
 assert hashlib.sha256(regular(repo/DOC/"original-module-identity.json")).hexdigest()=="e013b7dbbae5c3691a2fc7d137f86fabc58ab144746baf2ce402965c4569f931"
 actual={}
 text=own_git("ls-tree","-r",head,"--","Modules/AnytypeCore","Modules/Logger","Modules/AppTarget")
 for line in text.splitlines():
  meta,path=line.split("\t",1);mode,kind,oid=meta.split()
  assert kind=="blob" and path not in actual
  actual[path]={"gitBlob":oid,"gitMode":mode}
 assert set(actual)==set(identity["files"]) and len(actual)==68
 for rel,expected in identity["files"].items():
  assert actual[rel]=={"gitBlob":expected["gitBlob"],"gitMode":expected["gitMode"]},rel
  b=regular(repo/rel)
  assert len(b)==expected["bytes"] and hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==expected["gitBlob"],rel
 return {"changedFromQualifiedRoot":changed,"originalModuleFiles":68,
  "productBlob":product_blob,"fixtureBlob":"d684d6f7c3326057c81dacdd4e7a73321f4c1502"}

def remote_head(branch):
 value=own_git("ls-remote","--refs","origin","refs/heads/"+branch).split()
 assert len(value)==2 and value[1]=="refs/heads/"+branch
 return value[0]

def allocated_owned_bytes():
 total=0
 for d,dirs,files in os.walk(WORK,followlinks=False):
  for name in files:
   s=(P(d)/name).lstat();total+=s.st_blocks*512
 return total

for sig in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM]:
 signal.signal(sig,interrupted)
save()
try:
 signal.alarm(600)
 helper=P("/Users/m1/builds/pinkha-next-video-preview-255b921a/source/docs/validation/20261206-next-video-preview-lifetime/canonical-phase-accounting-r2.py")
 accounting=import_exact(helper,"77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6","owned_source_phase_accounting")
 proofdir=helper.parent/"canonical-phase-proof-inputs"
 r["canonicalProofs"]=accounting["validate_proofs"](proofdir)
 assert sha("/Users/m1/.local/share/mac-storage/mac_storage.py")=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
 capacity("capacity_before_git_writes")
 root_before=root_snapshot();r["rootBefore"]=root_before;save()
 r["xcode"]=run([DEV+"/usr/bin/xcodebuild","-version"])
 assert r["xcode"]=="Xcode 27.0\nBuild version 27A266a"
 remote=root_git("remote","get-url","origin")
 assert re.fullmatch(r"(https://github.com/davidpovarsky/anytype-swift(?:\.git)?|git@github.com:davidpovarsky/anytype-swift(?:\.git)?)",remote)
 original_identity=root_git("var","GIT_COMMITTER_IDENT")
 match=re.fullmatch(r"(.+) <([^<>\n]+)> \d+ [+-]\d{4}",original_identity)
 assert match
 env.update(GIT_AUTHOR_NAME=match.group(1),GIT_COMMITTER_NAME=match.group(1),
            GIT_AUTHOR_EMAIL=match.group(2),GIT_COMMITTER_EMAIL=match.group(2))
 lease={"project":"Anytype / Pinkha","workspace":str(repo),"agent_id":AGENT,
  "conversation_id":CONVERSATION,"run":RUN,"state":"running","pid":os.getpid(),"started":now(),
  "estimate_incremental_bytes":OWN_DISK,"estimate_memory_bytes":OWN_MEMORY,
  "purpose":"SpaceRecency source normal merges only; no compiler/generator/cache/native",
  "controller_sha256":EXECUTED_SOURCE_SHA256,"owned_children":[],"root_object_store_held":str(COMMON/"objects")}
 lease_save();r["lease_path"]=str(leasepath)
 acquire(WORK/"source-merge.lock")
 run(["git","init",str(repo)],30)
 own_git("remote","add","origin",remote)
 # This new independent repository has no shared refs or index. Its explicit
 # read-only object alternate remains a retention dependency of the root owner.
 alt=repo/".git/objects/info/alternates"
 assert not os.path.lexists(alt)
 with alt.open("x") as f:f.write(str(COMMON/"objects")+"\n")
 r["objectStoreDependency"]={"path":str(COMMON/"objects"),"owner":"Root original object store",
  "readOnlyAlternate":True,"rootRefsAndIndexShared":False,"ownershipReleased":False,
  "sourceRepositoryMustRemainInFutureRetentionInventory":True}
 own_git("sparse-checkout","init","--no-cone")
 own_git("sparse-checkout","set","--no-cone","--",
  "/"+PRODUCT,"/"+FIXTURE,"/"+APP_PIN,"/"+DOC+"/",
  "/Modules/AnytypeCore/","/Modules/Logger/","/Modules/AppTarget/","/AGENTS.md")
 branches=[
  ("baseline9","codex/chatgpt-wave15-next-space-recency-baseline-20261206",
   "98277436352e6c15208ef09812cbccae56f7fb34","767f5ea8a3c55d56d3a9cfde09540b5a53631e58"),
  ("candidate9","codex/chatgpt-wave15-next-space-recency-20261206",
   "8e04b60685efd89d77df15c6b366c29deb57e4ef","89dabea641dca102a47b65be2d8cd15de37a925f")]
 for cohort,branch,parent,blob in branches:
  assert remote_head(branch)==parent,"Source branch changed before fetch"
  own_git("fetch","--filter=blob:none","--no-tags","origin","refs/heads/"+branch,limit=120)
  assert own_git("rev-parse","FETCH_HEAD")==parent
 assert own_git("cat-file","-t",ROOT_REF)=="commit"
 capacity("capacity_before_normal_merges")
 for cohort,branch,parent,blob in branches:
  own_git("checkout","--detach",parent,limit=90)
  assert not own_git("status","--porcelain","--untracked-files=all")
  assert own_git("rev-parse","HEAD")==parent
  own_git("merge","--no-ff","--no-edit","-m",
    "Merge qualified root 144d1816 into original SpaceRecency "+cohort+" source",ROOT_REF,limit=90)
  merged=own_git("rev-parse","HEAD")
  assert own_git("rev-list","--parents","-n","1",merged).split()==[merged,parent,ROOT_REF]
  own_git("merge-base","--is-ancestor",parent,merged)
  own_git("merge-base","--is-ancestor",ROOT_REF,merged)
  exact=validate_tree(merged,blob)
  assert not own_git("status","--porcelain","--untracked-files=all")
  r["branches"].append({"cohort":cohort,"branch":branch,"oldPublicHead":parent,
    "merged":merged,"published":False,**exact});save()
  assert allocated_owned_bytes()<OWN_DISK,"Source allocated bytes exceeded declared bound"
 # Check the root and both remote expectations before either normal publication.
 assert root_snapshot()==root_before
 capacity("capacity_before_normal_push")
 for item in r["branches"]:assert remote_head(item["branch"])==item["oldPublicHead"]
 for item in r["branches"]:
  own_git("push","--porcelain","origin",item["merged"]+":refs/heads/"+item["branch"],limit=120)
  assert remote_head(item["branch"])==item["merged"]
  item["published"]=True;save()
 baseline=next(x for x in r["branches"] if x["cohort"]=="baseline9")
 own_git("checkout","--detach",baseline["merged"],limit=90)
 validate_tree(baseline["merged"],baseline["productBlob"])
 assert not own_git("status","--porcelain","--untracked-files=all")
 assert root_snapshot()==root_before
 r["rootAfter"]=root_snapshot()
 r["allocatedOwnedBytes"]=allocated_owned_bytes()
 assert r["allocatedOwnedBytes"]<OWN_DISK
 r["status"]="TWO_NORMAL_SOURCE_MERGES_PUBLISHED_ORIGINAL_INPUTS_EXACT_NATIVE_NOT_RUN"
 exit_code=0
except BaseException as error:
 r.update(status="SOURCE_STAGE_FAILED",error=repr(error),traceback=traceback.format_exc())
 exit_code=1
finally:
 finalizing=True;signal.alarm(0)
 try:
  for label,p in children:
   if id(p) not in retired and p.poll() is None:
    r.setdefault("cleanup",[]).append({"label":label,**stop_owned(p)})
  r["ownedClosure"]=[closure(label,p) for label,p in children]
  allclosed=all(id(p) in retired for _,p in children)
  r["allActualChildrenClosed"]=allclosed
  if root_before is not None:
   try:
    after=root_snapshot();r["rootAfter"]=after
    assert after==root_before,"Root original snapshot changed"
   except BaseException as e:
    r["rootVerificationError"]=repr(e);exit_code=1;r["status"]="SOURCE_STAGE_ROOT_VERIFICATION_FAILED"
  r["ownedClosure"]=[closure(label,p) for label,p in children]
  allclosed=all(id(p) in retired for _,p in children)
  r["allActualChildrenClosed"]=allclosed
  if not allclosed:r["status"]="CLOSURE_PENDING";exit_code=125
  r["finished"]=now();r["exit"]=exit_code
  r["ownKernelHighWaterBytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
  r["childKernelHighWaterBytes"]=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
  r["RSSMetric"]="individual kernel high-water observations; their sum is a conservative bound, not sampled simultaneous physical peak"
  if r["ownKernelHighWaterBytes"]+r["childKernelHighWaterBytes"]+24*MIB>OWN_MEMORY:
   r["resourceBudgetExceeded"]=True;exit_code=1;r["exit"]=1;r["status"]="SOURCE_STAGE_RESOURCE_BOUND_FAILED"
  if lease is not None:
   lease.update(state="finished" if allclosed else "running",closure_state="verified" if allclosed else "pending",
    closure_pending=not allclosed,finished=now() if allclosed else None,exit_code=exit_code,owned_process_closure=r["ownedClosure"])
   if allclosed:lease.pop("child_pid",None)
   lease_save()
  save()
 except BaseException as error:
  r["finalizationError"]=repr(error);exit_code=125;r["status"]="CLOSURE_PENDING"
  if lease is not None:
   lease.update(state="running",closure_pending=True,closure_state="pending")
   lease_save()
  save()
 finally:
  for lock in reversed(locks):fcntl.flock(lock.fileno(),fcntl.LOCK_UN);lock.close()
 print(json.dumps({"receipt":str(phase/"receipt.json"),"receiptSHA256":sha(phase/"receipt.json"),
  "status":r["status"],"exit":exit_code,"branches":r["branches"],
  "allActualChildrenClosed":r.get("allActualChildrenClosed"),"lease":str(leasepath) if lease else None,
  "leaseSHA256":sha(leasepath) if lease else None,"finished":r.get("finished"),
  "error":r.get("error"),"rootVerificationError":r.get("rootVerificationError"),
  "ownKernelHighWaterBytes":r.get("ownKernelHighWaterBytes"),"childKernelHighWaterBytes":r.get("childKernelHighWaterBytes")}),flush=True)
sys.exit(exit_code)
