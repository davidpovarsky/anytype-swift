#!/usr/bin/env python3
"""Finite genuine original VideoPreviewStorage Catalyst XCTest component gate.

Whole original product/fixture files, full untouched Cache24e and Apple frameworks.
No original App/SDK project changes, substitute implementation, simulator, or CI.
Baseline and candidate execute the same ten original-API fixtures.
"""
import argparse, datetime, fcntl, hashlib, importlib.util, json, os
from pathlib import Path as P
import re, resource, shutil, signal, socket, stat, subprocess, sys, time, traceback

GIB, MIB = 1024**3, 1024**2
AGENT = "agent-3f0aa566e5f5467cb3a39b8f30884658"
CONVERSATION = "conv-255b921ab603498188a57fe1ea49dfdb"
RUN = "chat-f5a7a372d31b4181a25a185af4a8ccc8"
ROOT_AGENT = "agent-47d24eb4e77347f6a89ad79ed46edd17"
WORK = P("/Users/m1/builds/pinkha-next-video-preview-255b921a")
STATE = P("/Users/m1/.local/state/mac-storage")
DEV = "/Applications/Xcode.app/Contents/Developer"
DOC = "docs/validation/20261206-next-video-preview-lifetime"
PRODUCT = "Anytype/Sources/ServiceLayer/VideoPreviewStorage/VideoPreviewStorage.swift"
FIXTURE = "AnyTypeTests/Services/VideoPreviewStorageLifetimeTests.swift"
APP_PIN = "Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
CACHE_REVISION = "24e47109e31b2031cb26e25cc1b81b607496066c"
DESTINATION = "platform=macOS,variant=Mac Catalyst,arch=arm64,id=00006020-001C403E2233C01E"
SCHEME = "OriginalVideoPreviewComponent"
OWN_DISK, OWN_MEMORY = 2*GIB, 1536*MIB

a = argparse.ArgumentParser()
a.add_argument("--source", required=True)
a.add_argument("--cohort", choices=["baseline10", "candidate10"], required=True)
a.add_argument("--attempt", required=True)
a.add_argument("--spec", required=True)
a.add_argument("--spec-sha256", required=True)
a.add_argument("--controller-sha256", required=True)
args = a.parse_args()
assert re.fullmatch("[a-f0-9]{40}", args.source)
assert re.fullmatch("[a-z0-9][a-z0-9-]{1,55}", args.attempt)
assert re.fullmatch("[a-f0-9]{64}", args.spec_sha256)
assert re.fullmatch("[a-f0-9]{64}", args.controller_sha256)
assert sys.platform == "darwin" and socket.gethostname() == "109bcd84-6a7a-475f-9c53-0cf427912d04"
assert os.getuid() == os.geteuid() == 501
repo = P(__file__).resolve().parents[3]
assert repo == WORK/"source" and repo.resolve() == repo
for path in [WORK, WORK/"evidence", repo]:
    s=path.lstat()
    assert stat.S_ISDIR(s.st_mode) and s.st_uid == 501 and path.resolve() == path
phase = WORK/"evidence"/args.attempt
assert not os.path.lexists(phase)
phase.mkdir(mode=0o700)
START = time.monotonic()
DEADLINE, HARD_DEADLINE = START+2100, START+2280
finalizing = False
env = dict(os.environ, DEVELOPER_DIR=DEV, LC_ALL="C")
children, locks = [], []
retired = {}
lease = leasepath = plan = owner = None
previous = component = generator = source_before = deps_before = None
cache_owner_path = WORK/"native-cache-owner.json"
exit_code = 125
r = {"schema":"pinkha-original-video-preview-native/1", "agent_id":AGENT,
     "conversation_id":CONVERSATION, "run":RUN, "source_sha":args.source,
     "cohort":args.cohort, "attempt":args.attempt, "status":"PREFLIGHT",
     "tests_run":0, "commands":[], "controller_sha256":args.controller_sha256,
     "budget":{"diskBytes":OWN_DISK,"memoryBytes":OWN_MEMORY},
     "scope":"Entire original VideoPreviewStorage + original Cache + genuine native AVFoundation fixtures. No full App, SwiftUI, SDK, memory-pressure eviction promise, disk-pruning, mid-decoder cancellation or codec-wide acceptance."}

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

def git(*argv):
    return run(["git","-C",str(repo),*argv])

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

def tracked_inputs(root,prefixes):
    root=P(root)
    text=run(["git","-C",str(root),"ls-files","-s","-z","--",*prefixes])
    rows={}
    for line in text.split("\0"):
        if not line: continue
        meta,rel=line.split("\t",1); mode,object_id,stage=meta.split()
        assert stage=="0" and rel not in rows
        path=root/rel
        if path.is_symlink():
            raw=os.readlink(path).encode()
            row={"type":"symlink","target":os.readlink(path)}
        else:
            raw=regular(path,64*MIB)
            row={"type":"file","bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
        actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert actual==object_id, "Original Git/source mismatch: "+rel
        rows[rel]={**row,"gitBlob":object_id,"gitMode":mode}
    assert rows
    return rows

def tree_manifest(root):
    root=P(root)
    assert root.is_dir() and not root.is_symlink() and root.resolve()==root
    paths=[root]; result={}
    for directory,ds,fs in os.walk(root,followlinks=False):
        remaining(); ds.sort(); fs.sort()
        paths.extend(P(directory)/name for name in ds+fs)
    for path in sorted(set(paths)):
        remaining(); before=path.lstat()
        row={"mode":stat.S_IMODE(before.st_mode)}
        if stat.S_ISLNK(before.st_mode):
            row.update(type="symlink",target=os.readlink(path))
        elif stat.S_ISDIR(before.st_mode):
            row["type"]="directory"
        elif stat.S_ISREG(before.st_mode):
            row.update(type="file",bytes=before.st_size,sha256=sha(path))
        else:
            raise AssertionError("Unsupported native artifact node: "+str(path))
        after=path.lstat()
        assert (before.st_dev,before.st_ino,before.st_mode,before.st_size,before.st_mtime_ns,before.st_ctime_ns)==(
            after.st_dev,after.st_ino,after.st_mode,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
        result[str(path.relative_to(root))]=row
    return result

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

def dependency_inputs():
    root=P(plan["sources"])/"checkouts"
    assert root.is_dir()
    repos={}
    for p in sorted(root.iterdir()):
        if not p.is_dir(): continue
        revision=run(["git","-C",str(p),"rev-parse","HEAD"])
        assert revision==CACHE_REVISION and revision not in repos
        assert not run(["git","-C",str(p),"status","--porcelain","--untracked-files=all"])
        entries=tracked_inputs(p,["."])
        assert entries["Package.swift"]["gitBlob"]=="30ce2b8d228e859add6daed0cc77ac32a8356d87"
        repos[revision]={"path":str(p),"files":entries}
    assert set(repos)=={CACHE_REVISION}, "Original complete Cache dependency graph mismatch"
    return repos

def resolved_pin():
    path=component/"Package.resolved"
    raw=regular(path); value=json.loads(raw)
    assert len(value["pins"])==1
    pin=value["pins"][0]
    assert pin["identity"]=="cache" and pin["kind"]=="remoteSourceControl"
    assert pin["location"]=="https://github.com/hyperoslo/Cache.git"
    assert pin["state"]["revision"]==CACHE_REVISION
    # The harness requests the exact revision, while the original App records
    # that same revision as7.4.0. A resolver-generated version, if any, must agree.
    assert pin["state"].get("version") in [None,"7.4.0"]
    return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "value":value,"createdByActualOriginalXcodeResolver":True}

def copy_tracked(root,entries,destination):
    root=P(root); destination=P(destination); destination.mkdir(parents=True,exist_ok=False)
    for rel,row in entries.items():
        remaining(); src=root/rel; dst=destination/rel
        assert not P(rel).is_absolute() and ".." not in P(rel).parts
        dst.parent.mkdir(parents=True,exist_ok=True)
        if row["type"]=="symlink":
            assert os.readlink(src)==row["target"]; os.symlink(row["target"],dst)
        else:
            assert sha(src)==row["sha256"]
            shutil.copy2(src,dst)
            assert sha(dst)==row["sha256"]
    return tree_manifest(destination)

def seal_custody():
    if source_before is None:
        return
    after=tracked_inputs(repo,[PRODUCT,FIXTURE,APP_PIN,DOC])
    put(phase/"source-inputs-after.json",after)
    assert after==source_before
    assert git("rev-parse","HEAD")==args.source and not git("status","--porcelain")
    r["source_stable"]=True
    copied=copy_tracked(repo,source_before,phase/"original-source")
    put(phase/"original-source-copy-manifest.json",copied)
    if component is not None:
        generator["checked_existing"](component,r["component_input_manifest"])
        target=phase/"component-inputs"; target.mkdir()
        for rel in r["component_input_manifest"]:
            dst=target/rel; dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(component/rel,dst)
        if r.get("resolved_pin"):
            assert resolved_pin()==r["resolved_pin"], "Actual resolved pin changed"
            shutil.copy2(component/"Package.resolved",target/"Package.resolved")
        put(phase/"component-source-manifest.json",tree_manifest(target))
        r["component_stable"]=True
    if deps_before is not None:
        deps_after=dependency_inputs()
        put(phase/"dependency-inputs-after.json",deps_after)
        assert deps_before==deps_after
        for revision,value in deps_after.items():
            copy_tracked(value["path"],value["files"],phase/"original-dependencies"/revision)
        r["dependencies_stable"]=True
    products=P(plan["derived"])/"Build/Products" if plan is not None else None
    if products is not None and products.exists():
        before=tree_manifest(products); target=phase/"native-products"
        shutil.copytree(products,target,symlinks=True)
        assert tree_manifest(target)==before==tree_manifest(products)
        put(phase/"native-products-manifest.json",before)
        r["native_products"]={"members":len(before),"path":str(target),
                             "manifestSHA256":sha(phase/"native-products-manifest.json")}
    else:
        r["native_products"]={"present":False}
    result=phase/"VideoPreviewLifetime.xcresult"
    if result.exists():
        rows=tree_manifest(result); put(phase/"xcresult-manifest.json",rows)
        assert rows==tree_manifest(result)
        r["xcresult_custody"]={"path":str(result),"members":len(rows),
            "manifestSHA256":sha(phase/"xcresult-manifest.json"),"outsideReusedCache":True}
    else:
        r["xcresult_custody"]={"present":False}
    # Failed fixtures already stay at their original owner-marked temporary
    # roots, and complete keepAlways attachments stay in the immutable xcresult.
    # No live temporary directory is inferred/deleted from an attachment string.
    r["failedFixturePolicy"]="Original fixture retains bytes on assertion/throw/drain failure; this controller never deletes temporary fixtures."
    r["custody_sealed"]=True

def expected_cases():
    text=(repo/FIXTURE).read_text()
    names=sorted("VideoPreviewStorageLifetimeTests/"+name+"()" for name in
        re.findall(r"    func (test\w+)\(",text))
    assert len(names)==len(set(names))==10
    return names

def actual_cases(tree,expected):
    nodes=[]
    def visit(value):
        if isinstance(value,dict):
            if value.get("nodeType")=="Test Case": nodes.append(value)
            for item in value.values(): visit(item)
        elif isinstance(value,list):
            for item in value: visit(item)
    visit(tree)
    assert len(nodes)==10
    found=[]
    for node in nodes:
        identifier=node.get("nodeIdentifier")
        assert isinstance(identifier,str)
        matches=[name for name in expected if identifier==name or identifier.endswith("/"+name)]
        assert len(matches)==1 and node.get("result") in ["Passed","Failed","Skipped"]
        found.append({"sourceCase":matches[0],"nativeIdentifier":identifier,
                      "result":node["result"],"nativeNode":node})
    assert sorted(x["sourceCase"] for x in found)==expected
    return found

def interrupted(signum,frame):
    if finalizing:
        r.setdefault("signalsDuringCleanup",[]).append({"signal":signum,"at":now()})
        return
    raise RuntimeError("Owned component interrupted by signal "+str(signum))

for sig in [signal.SIGTERM,signal.SIGINT,signal.SIGHUP,signal.SIGALRM]:
    signal.signal(sig,interrupted)
save()
try:
    signal.alarm(2100)
    assert sha(__file__)==args.controller_sha256
    spec_path=P(args.spec)
    assert spec_path==repo/DOC/"native-plan.json"
    assert sha(spec_path)==args.spec_sha256
    spec=json.loads(regular(spec_path))
    assert spec["schema"]=="pinkha-original-video-preview-plan/1"
    assert spec["ownDiskBytes"]==OWN_DISK and spec["ownMemoryBytes"]==OWN_MEMORY
    assert spec["destination"]==DESTINATION and spec["simulator"] is False and spec["jobs"]==1
    assert spec["controllerSHA256"]==args.controller_sha256
    assert spec["compilerAndNativeBeforeAllocation"]=="NOT_RUN"
    assert len(spec["peers"])==3 and {x["agent_id"] for x in spec["peers"]}=={
        ROOT_AGENT,"agent-30674a23edc04dc3b3771c6d255c64dd","agent-ebb7b5e133444fe2b05edab1e3730b6d"}
    for p in spec["peers"]:
        assert p["conversation_id"]==CONVERSATION
        assert type(p["diskBytes"]) is int and p["diskBytes"]>=0
        assert type(p["memoryBytes"]) is int and p["memoryBytes"]>=0
    assert git("rev-parse","HEAD")==args.source and not git("status","--porcelain")
    git("merge-base","--is-ancestor",spec["sourceBases"][args.cohort],args.source)
    r["policy_inputs"]={}
    for path,expected,required in [
        (P("/Users/m1/AGENTS.md"),"5732d515f02686712a71ddbfaa35e619817971a40abb2a84f861bd41c6293cdc",True),
        (P("/Users/m1/builds/AGENTS.md"),"a77f838d3190af534973dfa965364396a69201f73ac415b1579b0269fa360c76",False)]:
        try:
            raw=regular(path)
        except FileNotFoundError as e:
            assert not required
            r["policy_inputs"][str(path)]={"present":False,"error":repr(e)}; continue
        assert hashlib.sha256(raw).hexdigest()==expected
        assert b"mac-process-admission-policy-20261202" in raw
        r["policy_inputs"][str(path)]={"present":True,"sha256":expected}
    assert sha("/Users/m1/.local/share/mac-storage/mac_storage.py")=="612cb6b337fb1d7dca01f2d9bf361cc7d6462c6297431c2717528918a20bc2b9"
    r["xcode_version"]=run([DEV+"/usr/bin/xcodebuild","-version"])
    assert r["xcode_version"]=="Xcode 27.0\nBuild version 27A266a"
    r["swift_version"]=run(["xcrun","swift","--version"])
    assert os.uname().machine=="arm64"
    source_before=tracked_inputs(repo,[PRODUCT,FIXTURE,APP_PIN,DOC])
    put(phase/"source-inputs-before.json",source_before)
    r["source_input_count"]=len(source_before)
    generator=import_exact(repo/DOC/"prepare_component.py",spec["generatorSHA256"],
                           "pinkha_owned_original_video_component")
    inputs,provenance=generator["read_inputs"](repo,args.cohort)
    assert sha(repo/DOC/"ComponentPackage.swift")==spec["manifestSHA256"]
    assert sha(repo/DOC/"dependency-identity.json")==spec["dependencyIdentitySHA256"]
    accounting=import_exact(repo/DOC/"canonical-phase-accounting-r2.py",
        "77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6",
        "pinkha_owned_original_finite_phase_accounting")
    proofdir=repo/DOC/"canonical-phase-proof-inputs"
    for name in accounting["PROOF_FILES"]: regular(proofdir/name,MIB)
    r["canonical_proofs"]=accounting["validate_proofs"](proofdir)
    r["expected_case_names"]=expected_cases()
    capacity("capacity_before_cache_plan")
    plan=json.loads(run(["/Users/m1/.local/bin/mac-storage","plan","--workspace",str(repo),
        "--project","Anytype / Pinkha","--profile","original-video-preview-catalyst27",
        "--dependency-file",str(repo/DOC/"dependency-identity.json")]))
    assert plan["profile"]=="original-video-preview-catalyst27"
    for key in ["derived","sources","packages"]:
        p=P(plan[key])
        assert p.is_absolute() and p.resolve()==p and p.is_relative_to("/Users/m1/caches/managed")
    assert re.fullmatch("[a-f0-9]{24}",plan["job_key"])
    assert re.fullmatch("[a-f0-9]{24}",plan["package_key"])
    r["storage_plan"]=plan
    r["lock_paths"]=[
        acquire(STATE/"locks"/plan["workspace_lock_key"]),
        acquire(WORK/"native-cache.lock"),
        acquire(STATE/"locks"/(plan["package_key"]+".packages.lock"))]
    identity={"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
        "workspace":str(repo),"component":str(WORK/"component"),"profile":plan["profile"],
        **{k:plan[k] for k in ["job_key","package_key","derived","sources","packages"]}}
    if cache_owner_path.exists():
        owner=json.loads(regular(cache_owner_path))
        assert owner["identity"]==identity and not owner.get("active_phase")
        if owner.get("last_sealed_phase"):
            prior=P(owner["last_sealed_phase"])
            assert prior.parent==WORK/"evidence" and prior.resolve()==prior
            assert sha(prior/"receipt.json")==owner["last_sealed_receipt_sha256"]
            previous=json.loads(regular(prior/"receipt.json"))
            assert previous["cache_reuse_safe"] and previous["all_owned_processes_closed"]
    else:
        assert not any(os.path.lexists(plan[k]) for k in ["derived","sources","packages"])
        assert not os.path.lexists(WORK/"component"), "Unknown component workspace"
        owner={"identity":identity,"first_admitted_at":now()}
    capacity("capacity_before_staging")
    leasepath=STATE/"leases"/("pinkha-next-video-preview-255b921a-"+args.attempt+".json")
    assert not os.path.lexists(leasepath)
    lease={**plan,"agent_id":AGENT,"conversation_id":CONVERSATION,"run":RUN,
        "workspace":str(repo),"state":"running","pid":os.getpid(),"started":now(),
        "estimate_incremental_bytes":OWN_DISK,"estimate_memory_bytes":OWN_MEMORY,
        "source_head":args.source,"cohort":args.cohort,"simulator":False,"owned_children":[]}
    lease_save(); r["lease_path"]=str(leasepath)
    owner["active_phase"]=str(phase); put(cache_owner_path,owner)
    for key in ["derived","sources","packages"]:
        P(plan[key]).mkdir(parents=True,exist_ok=True)
    component,inventory,provenance=generator["stage"](repo,args.cohort,args.source,previous)
    r["component_input_manifest"]=inventory
    r["component_provenance"]=provenance
    put(phase/"component-inputs-before.json",inventory)
    flags=["-scheme",SCHEME,"-derivedDataPath",plan["derived"],
        "-clonedSourcePackagesDirPath",plan["sources"],"-packageCachePath",plan["packages"]]
    r["status"]="ORIGINAL_CACHE_RESOLUTION"; save()
    row,_,_=command("resolve",[DEV+"/usr/bin/xcodebuild","-resolvePackageDependencies",*flags],240,component)
    r["resolve_exit_code"]=row["exit"]
    assert row["exit"]==0
    r["resolved_pin"]=resolved_pin()
    put(phase/"resolved-pin.json",r["resolved_pin"])
    deps_before=dependency_inputs(); put(phase/"dependency-inputs-before.json",deps_before)
    r["dependency_input_count"]=sum(len(x["files"]) for x in deps_before.values())
    locked=[*flags,"-disableAutomaticPackageResolution","-onlyUsePackageVersionsFromResolvedFile"]
    row,out,_=command("destinations",[DEV+"/usr/bin/xcodebuild","-showdestinations",*locked],90,component)
    assert row["exit"]==0
    text=out.read_text()
    assert "Mac Catalyst" in text and "00006020-001C403E2233C01E" in text
    generator["checked_existing"](component,r["component_input_manifest"])
    capacity("capacity_before_native")
    result=phase/"VideoPreviewLifetime.xcresult"
    r["status"]="ORIGINAL_NATIVE_RUNNING"; save()
    row,_,_=command("native",[DEV+"/usr/bin/xcodebuild","test",*locked,
        "-destination",DESTINATION,"-jobs","1","-parallel-testing-enabled","NO",
        "-test-timeouts-enabled","YES","-default-test-execution-time-allowance","30",
        "-maximum-test-execution-time-allowance","60",
        "-only-testing:OriginalVideoPreviewComponentTests/VideoPreviewStorageLifetimeTests",
        "-resultBundlePath",str(result),"CODE_SIGNING_ALLOWED=NO"],900,component)
    r["native_exit_code"]=row["exit"]
    if result.exists():
        summary_row,out,_=command("xcresult-summary",
            ["xcrun","xcresulttool","get","test-results","summary","--path",str(result)],60)
        tree_row,tree_out,_=command("xcresult-tests",
            ["xcrun","xcresulttool","get","test-results","tests","--path",str(result)],60)
        if summary_row["exit"]==0 and tree_row["exit"]==0:
            summary=json.loads(out.read_bytes()); tree=json.loads(tree_out.read_bytes())
            r["actual_counts"]={k:summary.get(k) for k in
                ["totalTestCount","passedTests","failedTests","skippedTests"]}
            if summary.get("totalTestCount")==10:
                cases=actual_cases(tree,r["expected_case_names"])
                put(phase/"actual-cases.json",cases)
                r["tests_run"]=10; r["case_names_reconciled"]=True
    if args.cohort=="candidate10" and row["exit"]==0:
        assert r.get("case_names_reconciled") and r["actual_counts"]=={
            "totalTestCount":10,"passedTests":10,"failedTests":0,"skippedTests":0}
        r["status"]="CANDIDATE_10_ORIGINAL_NATIVE_PASS"
    elif args.cohort=="baseline10":
        r["status"]="BASELINE_ORIGINAL_NATIVE_RESULT_RETAINED"
    else:
        r["status"]="CANDIDATE_ORIGINAL_NATIVE_FAILURE_RETAINED"
    exit_code=row["exit"]
except BaseException as error:
    r.update(status="CONTROLLER_ERROR",error=repr(error),traceback=traceback.format_exc())
    exit_code=125
finally:
    finalizing=True; signal.alarm(0)
    try:
        for label,p in children:
            if id(p) not in retired and p.poll() is None:
                r.setdefault("owned_cleanup",[]).append({"label":label,**stop_owned(p)})
        observed=[closure(label,p) for label,p in children]
        all_closed=all(id(p) in retired for _,p in children)
        r["owned_process_closure"]=observed
        r["all_owned_processes_closed"]=all_closed
        if all_closed and source_before is not None:
            try:
                seal_custody()
            except BaseException as error:
                r["custody_error"]=repr(error); r["custody_traceback"]=traceback.format_exc()
                r["custody_sealed"]=False; exit_code=125
        else:
            r["custody_sealed"]=False
        # Sealing uses bounded tracked Git readers; include and close those real
        # command objects too before retiring the phase/cache reservation.
        observed=[closure(label,p) for label,p in children]
        all_closed=all(id(p) in retired for _,p in children)
        r["owned_process_closure"]=observed
        r["all_owned_processes_closed"]=all_closed
        r["cache_reuse_safe"]=bool(all_closed and r.get("custody_sealed")
            and r.get("source_stable") and r.get("component_stable")
            and (deps_before is None or r.get("dependencies_stable")))
        if not all_closed:
            r["status"]="CLOSURE_PENDING"; r["cache_reuse_safe"]=False; exit_code=125
        r.update(finished_at=now(),controller_exit_code=exit_code,
            controllerRSSBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            childrenKernelMaxRSSBytes=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
        if lease is not None:
            lease.update(state="finished" if all_closed else "running",
                closure_state="verified" if all_closed else "pending",
                closure_pending=not all_closed,owned_process_closure=observed,
                exit_code=exit_code,finished=now() if all_closed else None)
            if all_closed: lease.pop("child_pid",None)
            lease_save()
        save()
        if owner is not None and lease is not None:
            if r["cache_reuse_safe"]:
                owner["last_sealed_phase"]=str(phase)
                owner["last_sealed_receipt_sha256"]=sha(phase/"receipt.json")
                owner.pop("active_phase",None)
            put(cache_owner_path,owner)
    except BaseException as error:
        # Never mask unresolved work with a finished lease/cache ownership claim.
        r["finalization_error"]=repr(error); r["cache_reuse_safe"]=False; exit_code=125
        if lease is not None:
            lease.update(state="running",closure_pending=True,closure_state="pending",
                         phase="FINALIZATION_UNRESOLVED")
            lease_save()
        save()
    finally:
        for f in reversed(locks):
            fcntl.flock(f.fileno(),fcntl.LOCK_UN); f.close()
    print(json.dumps({k:r.get(k) for k in ["status","source_sha","cohort","tests_run",
        "actual_counts","native_exit_code","controller_exit_code","source_input_count",
        "dependency_input_count","cache_reuse_safe","all_owned_processes_closed",
        "finished_at","error","custody_error","finalization_error"]}),flush=True)
sys.exit(exit_code)
