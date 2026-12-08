import hashlib,json,os,socket,stat
from pathlib import Path
assert socket.gethostname()==CFG["host"] and os.getuid()==os.geteuid()==501
work=Path(CFG["workspace"]);control=Path(CFG["control"]);phase=control/"evidence"/CFG["attempt"]
assert work==Path("/Users/m1/builds/pinkha-next-atomic-storage-candidate-r6-controller-identity-255b921a-f4487ab8")
assert control==Path("/Users/m1/builds/pinkha-next-atomic-storage-controls-r6-controller-identity-255b921a-f4487ab8/native-candidate-r6-controller-identity")
assert CFG["attempt"]=="candidate-r6-controller-identity-20261208-f4487ab8"
state=Path("/Users/m1/.local/state/mac-storage/leases")
prefix="pinkha-next-atomic-storage-255b921a-"+CFG["attempt"]
r={"schema":"pinkha.atomic-storage-native-remote-closure-snapshot/1","signalsSent":False,"files":{},"processes":[],
   "allOriginalProcessesClosed":False,"nativeQualified":False}
def take(label,path,maximum=16*1024**2):
    path=Path(path);s=path.lstat()
    assert stat.S_ISREG(s.st_mode) and s.st_uid==501 and not path.is_symlink()
    assert path.resolve()==path and s.st_size<=maximum
    raw=path.read_bytes();value=json.loads(raw);after=path.lstat()
    assert (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    r["files"][label]={"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
    return value
def identity(value):
    assert value["agent_id"]==CFG["agent"] and value["conversation_id"]==CFG["conversation"] and value["run"]==CFG["run"]
def absent(pid,group=False):
    assert type(pid) is int and pid>1
    try:(os.killpg if group else os.kill)(pid,0);return False
    except ProcessLookupError:return True
    except PermissionError:return False
def probe(label,pid,pgid,required=True):
    assert pid==pgid
    row={"label":label,"pid":pid,"pgid":pgid,"pidAbsent":absent(pid),"groupAbsent":absent(pgid,True),
         "signalsSent":False,"requiredCurrentClosure":required,"historicalClosedIdentityDoesNotReacquireOwnership":not required}
    r["processes"].append(row)
    return row["pidAbsent"] and row["groupAbsent"]
def control_hash(name,expected):
    path=control/name;st=path.lstat()
    assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_uid==501
    raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==expected
    r["files"]["control-"+name]={"path":str(path),"bytes":len(raw),"sha256":expected}

supervisor_path=control/(CFG["attempt"]+"-supervisor.json")
inner_path=phase/"receipt.json"
inner_lease=state/(prefix+".json");supervisor_lease=state/(prefix+"-supervisor.json")
if not os.path.lexists(supervisor_path):
    if os.path.lexists(control/"bootstrap-receipt.json"):
        boot=take("bootstrap",control/"bootstrap-receipt.json")
    else:
        boot=CFG.get("actualBootstrapOutput")
        assert isinstance(boot,dict),"No actual bootstrap receipt/output; closure stays unknown"
    identity(boot)
    assert boot["schema"]=="pinkha.atomic-storage-native-bootstrap/1" and boot["source"]==CFG["source"]
    assert boot["host"]==CFG["host"] and boot["childrenSpawned"]==0
    assert boot["handoffStarted"] is False, "Supervisor handoff ambiguity is retained"
    assert not os.path.lexists(inner_path) and not os.path.lexists(inner_lease) and not os.path.lexists(supervisor_lease)
    assert not os.path.lexists(work)
    assert probe("actual-bootstrap",boot["pid"],boot["pgid"])
    assert type(boot["exitCode"]) is int and boot["exitCode"]!=0
    r.update(allOriginalProcessesClosed=True,supervisorExit=boot["exitCode"],
             nativeResult={"status":boot["status"],"tests_run":0,"nativeDispatched":False,"error":boot.get("error")},
             nativeQualified=False,bootstrapOnlyRefusal=True)
else:
    outer=take("supervisorReceipt",supervisor_path);identity(outer)
    assert outer["schema"]=="pinkha.atomic-storage-native-supervisor/1"
    assert outer["source_sha"]==CFG["source"] and outer["attempt"]==CFG["attempt"]
    assert outer["supervisor_sha256"]==CFG["supervisorSHA256"]
    assert outer["controller_sha256"]==CFG["controllerSHA256"]
    assert outer["source_spec_sha256"]==CFG["nativeSpecSHA256"]
    assert outer["allocation_plan_sha256"]==CFG["allocationSHA256"]
    assert outer["allOriginalProcessesClosed"] is True and outer["status"]=="ORIGINAL_RESULT_RETAINED_ALL_OWNED_CLOSED"
    assert not outer.get("outputCloseErrors") and not outer.get("launchIdentityUnknown")
    outer_lease=take("supervisorLease",supervisor_lease);identity(outer_lease)
    assert outer_lease["schema"]=="pinkha.atomic-storage-native-supervisor-lease/1"
    assert outer_lease["source_head"]==CFG["source"] and outer_lease["attempt"]==CFG["attempt"]
    assert outer_lease["workspace"]==str(control)
    assert outer_lease["controller_sha256"]==CFG["controllerSHA256"]
    assert outer_lease["supervisor_sha256"]==CFG["supervisorSHA256"]
    assert outer_lease["allocation_plan_sha256"]==CFG["allocationSHA256"]
    assert outer_lease["source_spec_sha256"]==CFG["nativeSpecSHA256"]
    assert outer_lease["pid"]==outer["wrapperPID"] and outer_lease["pgid"]==outer["wrapperPGID"]
    assert outer_lease["state"]=="finished" and outer_lease["closure_pending"] is False and outer_lease["closure_state"]=="verified"
    assert not outer_lease.get("child_pid") and outer_lease["exit_code"]==outer["exitCode"]
    assert probe("actual-supervisor",outer["wrapperPID"],outer["wrapperPGID"])
    control_hash("remote_supervisor.py",CFG["supervisorSHA256"])
    control_hash("run_original_anytypecore_baseline.py",CFG["controllerSHA256"])
    control_hash("native-spec.json",CFG["nativeSpecSHA256"])
    control_hash("root-allocation.json",CFG["allocationSHA256"])
    if outer.get("noControllerDispatched"):
        assert not os.path.lexists(inner_path) and not os.path.lexists(inner_lease) and not os.path.lexists(work)
        assert outer["exitCode"]!=0
        r.update(supervisorExit=outer["exitCode"],allOriginalProcessesClosed=True,nativeQualified=False,
                 nativeResult={"status":outer["status"],"tests_run":0,"nativeDispatched":False})
    else:
        inner=take("nativeReceipt",inner_path);identity(inner)
        assert inner["schema"]=="pinkha.original-atomic-storage-native-controller/1"
        assert inner["source"]==CFG["source"] and inner["attempt"]==CFG["attempt"] and inner["cohort"]=="candidate"
        assert inner["controllerSHA256"]==CFG["controllerSHA256"] and inner["specSHA256"]==CFG["nativeSpecSHA256"]
        assert inner["allocationSHA256"]==CFG["allocationSHA256"]
        assert inner["workspace"]==str(work) and inner["phase"]==str(phase)
        assert inner["controller_pid"]==outer["controllerPID"] and inner["controller_pgid"]==outer["controllerPGID"]
        assert inner["allActualChildrenClosed"] is True and inner["innerChildrenClosed"] is True and inner["closure_pending"] is False
        assert not inner.get("terminalWriteError")
        assert probe("actual-native-controller",inner["controller_pid"],inner["controller_pgid"])
        assert outer["controllerClosure"]["closureVerified"] is True and outer["controllerClosure"]["exit"]==inner["exit"]
        for item in inner["commands"]:
            assert not item.get("launchIdentityUnknown")
            if not item.get("launchStarted"):continue
            assert item["parentReaped"] is True and item["signalAuthorityRetired"] is True and item["closureVerified"] is True
            assert not item.get("outputCloseErrors")
            probe("historically-closed-"+item["label"],item["pid"],item["pgid"],False)
        if os.path.lexists(inner_lease):
            lease=take("nativeLease",inner_lease);identity(lease)
            assert lease["schema"]=="pinkha.atomic-storage-native-lease/1"
            assert lease["source"]==CFG["source"] and lease["workspace"]==str(work)
            # Preserve the original mutable child-label phase; attempt is bound above and in the lease path.
            lease_children=lease["owned_children"]; assert isinstance(lease_children,list)
            launched=[{"phase":item["label"],"pid":item["pid"],"pgid":item["pgid"]}
                      for item in inner["commands"] if item.get("launchStarted") is True]
            assert lease_children==(launched[-len(lease_children):] if lease_children else [])
            assert lease["phase"]==(lease_children[-1]["phase"] if lease_children else CFG["attempt"])
            assert lease["controllerSHA256"]==CFG["controllerSHA256"] and lease["specSHA256"]==CFG["nativeSpecSHA256"]
            assert lease["pid"]==inner["controller_pid"] and lease["pgid"]==inner["controller_pgid"]
            assert lease["state"]=="finished" and lease["closure_pending"] is False and lease["closure_state"]=="verified"
            assert not lease.get("child_pid") and lease["exit"]==inner["exit"]
            assert all(item.get("historicallyClosed") is True for item in lease["actual_children"])
        else:
            assert inner["exit"]!=0 and inner["nativeDispatched"] is False and inner["cacheReuseSafe"] is False
        qualified=(inner["exit"]==0 and inner["nativeAcceptance"] is True and inner["tests_run"]==10
            and inner.get("custodyComplete") is True and inner.get("sourceStable") is True
            and inner.get("dependenciesStable") is True and inner["cacheReuseSafe"] is True
            and inner.get("resolverOutputsStable") is True and inner.get("originalPinStable") is True
            and inner.get("sourceAndDependencyProofComplete") is True)
        if inner["exit"]==0:
            assert qualified
            assert inner["sourceInputCount"]==69 and inner["sourceInputBytes"]==150745
            assert inner["actualCases"]["counts"]=={"totalTestCount":10,"passedTests":10,"failedTests":0,"skippedTests":0}
            assert inner["actualCases"]["complete10"] is True and inner["actualCases"]["nativeAcceptance"] is True
            assert inner["completeCustody"]["allMembersReadBack"] is True and inner["completeCustody"]["liveTreesStable"] is True
        r.update(supervisorExit=outer["exitCode"],allOriginalProcessesClosed=True,nativeQualified=qualified,
                 nativeResult={k:inner.get(k) for k in ("status","exit","tests_run","nativeExit","nativeAcceptance",
                   "nativeDispatched","resolveDispatched","resolveExit","sourceStable","dependenciesStable",
                    "resolverOutputsStable","originalPinStable","sourceAndDependencyProofComplete",
                    "custodyComplete","cacheReuseSafe","actualCases","error")})
print(json.dumps(r,sort_keys=True))
