#!/usr/bin/env python3
"""Read-only Root custody/Git acceptance of Heading Paragraph Core10; no native replay."""
import pathlib,tarfile,json,hashlib,subprocess,os,stat,re,datetime,resource,fcntl,signal,time,socket,sys,traceback
P=pathlib.Path
ROOT=P("/Users/m1/builds/pinkha-next-255b921a")
REPO=ROOT/"color-cohort"
KIT=P("/Users/m1/caches/DerivedData/pinkha-next-255b921a-source-drop-review/checkouts/TorahInspectorKit")
OUT=ROOT/"evidence/intake-heading-paragraph-20261206"
SPEC=OUT/"root-verifier-input.json"
SOURCE="2ebbf65d740d487bfe6abd263fbbd35aa48321eb"
LEAF="85656f41d82b4b0778d1c966dd9cf4e9f02f5d7e"
SPEC_SHA="feddecd16a3485bdf20546902a8f3fbd17322f8cdca64f0e2dfb880a0a7fc013"
START=time.monotonic()
CHILDREN=[]
RETIRED={}
PROOF=OUT/"root-verification-r2.json"
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def budget():
    assert time.monotonic()-START<300,"bounded read-only verification"
    assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<=256*1024**2,"root memory bound"
def sha(data):return hashlib.sha256(data).hexdigest()
def fs(path):
    h=hashlib.sha256()
    with P(path).open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):budget();h.update(chunk)
    return h.hexdigest()
def observe(child):
    if id(child) in RETIRED:return RETIRED[id(child)]
    row={"pid":child.pid,"pgid":child.pid,"exitCode":child.poll(),"parentReaped":child.poll() is not None}
    for key,fn in [("pidAbsent",os.kill),("groupAbsent",os.killpg)]:
        try:fn(child.pid,0);row[key]=False
        except ProcessLookupError:row[key]=True
        except PermissionError:row[key]=False
    if row["parentReaped"] and row["pidAbsent"] and row["groupAbsent"]:
        row.update(retiredAt=now(),futureSignalAuthority=False);RETIRED[id(child)]=row
    return row
def stop_owned(child):
    if id(child) in RETIRED:return
    for sig,grace in [(signal.SIGTERM,10),(signal.SIGKILL,5)]:
        row=observe(child)
        if id(child) in RETIRED:return
        if child.poll() is not None:return # Reaped numeric identity never authorizes a new signal.
        try:os.killpg(child.pid,sig)
        except ProcessLookupError:pass
        try:child.wait(timeout=grace)
        except subprocess.TimeoutExpired:pass
    assert id(child) in RETIRED or observe(child)["groupAbsent"],"owned Git group still live"
def g(*args,where=REPO,data=None):
    budget()
    mask=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM})
    child=None
    try:
        argv=["git","-C",str(where),*args]
        envelope="import json,os,signal,sys;signal.pthread_sigmask(signal.SIG_SETMASK,set(json.loads(sys.argv[1])));a=json.loads(sys.argv[2]);os.execvpe(a[0],a,os.environ)"
        child=subprocess.Popen([sys.executable,"-c",envelope,json.dumps(sorted(int(x) for x in mask)),json.dumps(argv)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
        CHILDREN.append(child)
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
    try:
        out,err=child.communicate(data,timeout=min(45,max(1,285-(time.monotonic()-START))))
    except BaseException:
        stop_owned(child);raise
    row=observe(child)
    assert id(child) in RETIRED and row["exitCode"]==0,(args,err[-2000:],row)
    return out
def interrupt(signum,frame):raise InterruptedError("Root bounded verification signal "+str(signum))
def regular(path,expected=None):
    path=P(path);st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and path.resolve()==path and st.st_uid==501,str(path)
    if expected is not None:
        size=expected.get("size",expected.get("bytes"))
        if size is not None:assert st.st_size==size,str(path)
        if "mode" in expected:assert stat.S_IMODE(st.st_mode)==expected["mode"],str(path)
        assert fs(path)==expected["sha256"],str(path)
    return st
def node(kept,member,identity=None):
    data=kept[member]
    if identity:
        assert sha(data)==identity["sha256"],member
        if "bytes" in identity:assert len(data)==identity["bytes"],member
    return json.loads(data)
def git_bind(records,bindings,prefix,revision,where,actual=None):
    names=list(bindings)
    tree={}
    for line in g("ls-tree","-r",revision,where=where).splitlines():
        meta,name=line.split(b"\t",1);mode,kind,blob=meta.decode().split()
        tree[name.decode()]=(mode,kind,blob)
    for name,v in bindings.items():
        budget();a=records[prefix+"/"+name]
        assert tree[name]==(v["gitMode"],"blob",v["gitBlob"]),name
        assert a["gitBlob"]==v["gitBlob"] and a["sha256"]==v["sha256"] and a["size"]==v["size"],name
        assert (a["mode"]&0o111)==(int(v["gitMode"],8)&0o111),name
        if actual is not None:assert actual[name]=={"sha256":v["sha256"],"size":v["size"]},name
        if where==KIT:regular(KIT/name,a)
def scan(packet,needed):
    archive=P(packet["path"]);regular(archive,packet)
    root=packet["manifestPath"].removesuffix("manifest.json")
    records={};kept={}
    with tarfile.open(archive,"r|gz") as stream:
        for member in stream:
            budget()
            assert member.isfile() and member.name.startswith(root) and ".." not in P(member.name).parts
            assert member.name not in records and not P(member.name).is_absolute()
            h=hashlib.sha256();blob=hashlib.sha1(("blob "+str(member.size)+"\0").encode())
            retain=member.name in needed
            if retain:assert member.size<2*1024**2,member.name
            parts=[]
            with stream.extractfile(member) as f:
                for chunk in iter(lambda:f.read(1024*1024),b""):
                    budget();h.update(chunk);blob.update(chunk)
                    if retain:parts.append(chunk)
            records[member.name]={"size":member.size,"mode":member.mode,"sha256":h.hexdigest(),"gitBlob":blob.hexdigest()}
            if retain:kept[member.name]=b"".join(parts)
    assert set(kept)==set(needed),"all required metadata retained"
    assert len(records)==packet["regularMembers"]==861
    manifest=node(kept,packet["manifestPath"],{"sha256":packet["manifestSHA256"]})
    assert manifest["schema"]==packet["manifestSchema"]=="pinkha-evidence-files/1"
    expected={root+k for k in manifest["files"]}
    assert len(expected)==packet["indexedFiles"]==860 and expected==set(records)-{packet["manifestPath"]}
    for name,v in manifest["files"].items():
        assert set(v)=={"size","mode","sha256"}
        for key,value in v.items():assert records[root+name][key]==value,(name,key)
    return records,kept
assert socket.gethostname()=="109bcd84-6a7a-475f-9c53-0cf427912d04" and os.getuid()==os.geteuid()==501
assert not PROOF.exists()
assert fs(SPEC)==SPEC_SHA
s=json.loads(SPEC.read_bytes())
assert s["schema"]=="pinkha-heading-paragraph-root-verifier-input/1" and s["nativeSource"]==SOURCE
for sig in [signal.SIGALRM,signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,interrupt)
signal.alarm(300)
try:
    before_status=g("status","--porcelain=v1","-z");before_head=g("rev-parse","HEAD").decode().strip()
    assert before_head=="e8b7064b0aae93d424066bf3faa4a3189f60a906"
    g("fetch","origin",LEAF)
    changes=g("diff","--name-only",SOURCE,LEAF).decode().splitlines()
    assert len(changes)==8 and all(x.startswith("docs/validation/20261206-next-heading-paragraph/") for x in changes)
    for path in s["expectedChangedProductPaths"]:assert g("rev-parse",SOURCE+":"+path)==g("rev-parse",LEAF+":"+path)
    assert g("show",LEAF+":docs/validation/20261206-next-heading-paragraph/root-verifier-input.json")==SPEC.read_bytes()
    needed=["heading-paragraph-2ebbf65-evidence-r2/manifest.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/source-before.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/source-after.json","heading-paragraph-2ebbf65-evidence-r2/source-git-bindings.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/dependency-before.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/dependency-after.json","heading-paragraph-2ebbf65-evidence-r2/dependency-git-bindings.json","heading-paragraph-2ebbf65-evidence-r2/supplemental-git-bindings.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/receipt.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/swift-test.log","heading-paragraph-2ebbf65-evidence-r2/native-r2/binary-manifest.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/managed-lease-closure.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/independent-readback-r2-schema/receipt.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/independent-readback-r2-schema/numeric-identity-supplement.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/cache-reuse.json","heading-paragraph-2ebbf65-evidence-r2/native-r2/receipt.json","heading-paragraph-2ebbf65-evidence-r2/prior-comparison/packet-bindings.json","heading-paragraph-2ebbf65-evidence-r2/prior-comparison/root-verification-r2.json"]
    records,kept=scan(s["packet"],needed)
    for key,where,revision in [("sources",REPO,SOURCE),("dependency",KIT,s["dependency"]["ref"])]:
        part=s[key];before=node(kept,part["before"]);after=node(kept,part["after"]);bindings=node(kept,part["bindingMember"])
        assert before==after and len(before)==part["count"] and set(before)==set(bindings)
        git_bind(records,bindings,part["prefix"],revision,where,before)
    inputs=node(kept,s["sources"]["before"])
    supplemental=node(kept,s["supplemental"]["bindingMember"])
    assert len(supplemental)==8 and set(supplemental)==set(s["supplemental"]["paths"])
    git_bind(records,supplemental,s["supplemental"]["prefix"],SOURCE,REPO)
    raw=node(kept,s["native"]["receipt"]["member"],s["native"]["receipt"])
    assert raw["source"]==SOURCE and raw["sourceCount"]==290 and raw["dependencyCount"]==417 and raw["exitCode"]==0
    for key in ["nativeAcceptance","nativeDispatched","nativeProcessClosureVerified",*s["native"]["stableFlags"],"oldSourcePointersUnchanged"]:assert raw[key] is True,key
    assert not raw["ownNativeAfter"]
    expected=s["native"]["expectedMethods"];assert len(expected)==len(set(expected))==10
    for key in ["expectedMethods","startedMethods","passedMethods"]:assert sorted(raw[key])==sorted(expected)
    assert raw["methodWitness"]=={name:1 for name in expected}
    log=kept[s["native"]["log"]["member"]];assert sha(log)==s["native"]["log"]["sha256"]
    text=log.decode();case_rows=re.findall(r"^Test Case '-\[[^ ]+ (test\w+)\]' (started|passed|failed)\b",text,re.M)
    for state in ["started","passed"]:assert sorted(name for name,status in case_rows if status==state)==sorted(expected)
    assert not [name for name,status in case_rows if status=="failed"]
    summaries=[tuple(map(int,v)) for v in re.findall(r"Executed (\d+) tests?, with (\d+) failures? \((\d+) unexpected\)",text)]
    assert summaries and all(v==(10,0,0) for v in summaries)
    assert raw["runnerSHA256"]=="c768ae988c8d4d683b968c84d1dd1a48cdd9319eff26dc47b7634600276be818"
    for digest in [raw["runnerSHA256"],"e6acd3e85e4429c79e61427e98679bbd54606c5837f6e0b94a0c900e1aefe040","77ffe2813a58313da5620b0a7681f3547275751c8256cd0a97235bc240a3c5d6"]:
        assert any(v["sha256"]==digest for v in records.values()),digest
    grammar=raw["appGrammar"];assert len(grammar)==3 and {v["path"] for v in grammar}==set(s["native"]["grammarPaths"])
    for item in grammar:
        assert item["exitCode"]==0 and item["closureVerified"] is True and item["sha256"]==inputs[item["path"]]["sha256"]
        assert item["command"][:4]==["/usr/bin/xcrun","swiftc","-frontend","-parse"]
        assert len(item["checks"])==2 and all(v["closed"] and v["result"]=="ESRCH" for v in item["checks"]) and not item["group"]["pids"]
        assert any(v["sha256"]==item["logSHA256"] for v in records.values())
    binary=node(kept,s["products"]["manifest"]["member"],s["products"]["manifest"])
    assert len(binary)==raw["binary"]["members"]==raw["binary"]["regularCount"]==38
    assert raw["binary"]["manifestSHA256"]==s["products"]["manifest"]["sha256"]
    assert raw["binary"]["original"]==s["products"]["liveOriginal"]
    assert P(raw["binary"]["sealed"]).is_relative_to(ROOT/"heading-paragraph-native")
    assert binary[s["products"]["executable"]["path"]]=={k:v for k,v in s["products"]["executable"].items() if k!="path"}
    for name,v in binary.items():
        for key,value in v.items():assert records[s["products"]["prefix"]+"/"+name][key]==value,(name,key)
        for folder in [raw["binary"]["original"],raw["binary"]["sealed"]]:regular(P(folder)/name,v)
    root=s["packet"]["manifestPath"].removesuffix("manifest.json")
    managed=node(kept,s["closure"]["managedClosureMember"]);assert managed==raw["managedLeaseClosure"]
    assert managed["verified"] is True and len(managed["children"])==4
    child_ids=set(s["closure"]["grammarPIDs"]+[s["closure"]["nativePID"]])
    assert {v["pid"] for v in managed["children"]}==child_ids=={raw["pid"],*(x["pid"] for x in grammar)}
    for child in managed["children"]:
        assert child["verified"] is True and child["waitedCode"]==0 and not child["group"]["pids"]
        assert child["futureSignalAuthority"] is False and child["reacquiresSignalAuthority"] is False and child["identityRetiredAt"]
        assert len(child["checks"])==2 and all(v["closed"] and v["result"]=="ESRCH" for v in child["checks"])
    independent=node(kept,s["closure"]["independent"]["member"],s["closure"]["independent"])
    assert independent["schema"]=="pinkha-heading-paragraph-independent-readback/1" and independent["source"]==SOURCE
    assert independent["sourceCount"]==290 and independent["dependencyCount"]==417 and independent["sealedAndLiveBinaryFiles"]==38
    assert independent["finitePhaseClosed"] is True and independent["currentNumericObservationsAuthorizeNoSignal"] is True
    assert sorted(independent["nativeMethods"])==sorted(expected) and independent["oldPointerGuardCount"]==4
    lease_spec=s["closure"]["managedLeaseSnapshot"];regular(lease_spec["path"],lease_spec)
    assert independent["managedLease"]["sha256"]==lease_spec["sha256"]
    regular(independent["managedLease"]["path"],independent["managedLease"])
    lease=json.loads(P(lease_spec["path"]).read_bytes())
    assert lease["state"]=="finished" and lease["finished"]==lease_spec["finished"]==independent["managedLeaseFinished"]
    numeric=node(kept,s["closure"]["numericSupplement"]["member"],s["closure"]["numericSupplement"])
    assert numeric["priorProofSHA256"]==s["closure"]["independent"]["sha256"]
    assert {v["numericID"] for v in numeric["currentObservations"]}==child_ids|{s["closure"]["controllerPID"]}
    for item in numeric["currentObservations"]:
        assert item["pidProbe"]==item["groupProbe"]=="ESRCH" and not item["groupMembers"] and item["signalAuthority"] is False
    old=s["oldPointers"]
    before=node(kept,old["before"]["member"])[old["before"]["field"]]
    after=node(kept,old["after"]["member"])[old["after"]["field"]]
    assert before==after and len(before)==4 and set(before)==set(old["exactPaths"])
    for path,value in before.items():
        if value is None:assert not os.path.lexists(path),path
        else:regular(path,value)
    originals=s["originalComparison"];bindings=node(kept,originals["packetBindingsMember"])
    assert len(bindings)==2
    for kind in ["success","failure"]:
        old_packet=originals[kind]["packet"];regular(old_packet["path"],old_packet)
        assert any(v["path"]==old_packet["path"] and v["sha256"]==old_packet["sha256"] and v["bytes"]==old_packet["bytes"] and v["copied"] is False for v in bindings)
    original=originals["success"];regular(original["rootProof"],{"sha256":original["rootProofSHA256"]})
    assert sha(kept[originals["rootProofMember"]])==original["rootProofSHA256"]=="726adf29884ef545b8b4803b2827d6c13967e425ceab8d527df456376d48586c"
    regular(original["receipt"],{"sha256":original["receiptSHA256"]})
    regular(original["binaryManifest"],{"sha256":original["binaryManifestSHA256"]})
    for key in ["readbackR1Failure","readbackR1Source","correctedReaderSource"]:assert s["readerCorrections"][key] in records
    observations=[]
    for pid in sorted(child_ids|{s["closure"]["controllerPID"]}):
        row={"numericID":pid,"newSignalAuthority":False}
        for key,fn in [("currentPID",os.kill),("currentGroup",os.killpg)]:
            try:fn(pid,0);row[key]="PRESENT_UNATTRIBUTED"
            except ProcessLookupError:row[key]="ESRCH"
            except PermissionError:row[key]="EPERM_UNATTRIBUTED"
        observations.append(row)
    locks=independent["locks"];assert len(locks)==3
    expected_locks={str(ROOT/".research-native.lock"),"/Users/m1/.local/state/mac-storage/locks/5892e2527541cea183df2e49.workspace.lock","/Users/m1/.local/state/mac-storage/locks/e3531a887f6906ebc8518a71.workspace.lock"}
    assert {v["path"] for v in locks}==expected_locks and all(v["free"] is True for v in locks)
    for row in locks:
        regular(row["path"])
        with P(row["path"]).open("r") as f:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
    assert g("status","--porcelain=v1","-z")==before_status and g("rev-parse","HEAD").decode().strip()==before_head
    assert fs(SPEC)==SPEC_SHA and fs(s["packet"]["path"])==s["packet"]["sha256"]
    budget()
    proof={"schema":"pinkha-root-heading-paragraph-verification/1","at":now(),"source":SOURCE,"publishedLeaf":LEAF,"rootHeadUnchanged":before_head,
      "verifierSHA256":fs(__file__),"specSHA256":SPEC_SHA,"packetSHA256":s["packet"]["sha256"],"regularMembers":861,"indexedMembers":860,
      "sourceGitBindings":290,"originalKitGitBindings":417,"supplementalOriginalContracts":8,"executedBinaryMembers":38,
      "actualCoreMethods":expected,"xctestSummaries":summaries,"rawReceiptSHA256":s["native"]["receipt"]["sha256"],
      "rawLogSHA256":s["native"]["log"]["sha256"],"binaryManifestSHA256":s["products"]["manifest"]["sha256"],
      "historicalChildrenClosed":4,"threeLocksAvailable":True,"exactOldPointersUnchanged":4,
      "originalComparisonPacketsReusedByExactHash":2,"originalRootComparisonProofSHA256":original["rootProofSHA256"],
      "currentNumericObservations":observations,"newSignalAuthority":False,"originalFailedReadersRetained":True,
      "appGrammarFiles":3,"appTypecheck":"NOT_RUN","appNativeSix":"NOT_RUN","mountedCaptureACKUndo":"NOT_RUN",
      "device":"NOT_RUN","nativeReplay":False,"postNativeProductChanges":False,"rootStatusSHA256":sha(before_status),
      "gitReaderChildrenClosed":[observe(p) for p in CHILDREN],"elapsedSeconds":time.monotonic()-START,
      "selfKernelMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    assert len(RETIRED)==len(CHILDREN)
    with PROOF.open("x") as f:json.dump(proof,f,indent=2);f.write("\n")
    print(json.dumps({"path":str(PROOF),"sha256":fs(PROOF),"proof":proof}),flush=True)
finally:
    signal.alarm(0)
    for sig in [signal.SIGHUP,signal.SIGINT,signal.SIGTERM]:signal.signal(sig,signal.SIG_IGN)
    for child in CHILDREN:
        if id(child) not in RETIRED:stop_owned(child)
