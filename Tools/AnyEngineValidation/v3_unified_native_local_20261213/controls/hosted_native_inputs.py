"""Fixed local admission and exact source composition for the current native producer.

This module reads immutable inputs and creates only the declared per-run source.
It neither selects a runtime identity nor grants a build from historical evidence.
"""
from __future__ import annotations
import base64
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import re
import shutil
import stat
import sys
import tarfile
import time

GIB, MIB = 1024**3, 1024**2
BASE_MANIFEST_SHA = "8ac407e75a4bfb42c359a2f72b3822c44990caedf2351d00d78315de5c96a04b"
BASE_ARCHIVE_SHA = "c70592e4ae160cbb5cb8eda3cb1caed08f727476a5c9fac7c207593cd9315830"
E305_MANIFEST_SHA = "e30582913f15cecee4732b9cc41ad23662c8d38832b97389ea991ad17d01fb07"
E305_OVERLAY_SHA = "38028c6869f6654989dd0033d7311241b29571928efcccca9f6231a64c5d6bf1"
DEPENDENCY_ARCHIVE_SHA = "a20d84bcffa31bab35909ad0555142ec5b1f54f07c1482fb023675ad81309159"
GO_ARCHIVE_SHA = "91a44a2b8a716600ad94a4f143e156116620db8828086a6e3602291be9bd0bb4"
GO_ARCHIVE_BYTES = 68231011
PHASES = ("native-materialize", "native-prepare", "native-simulator",
          "native-device", "native-assemble")
STATUS = {
    "native-materialize":"SOURCE_MATERIALIZED_NOT_BUILT",
    "native-prepare":"PASS_CURRENT_NATIVE_PREPARATION_NOT_APP_ACCEPTANCE",
    "native-simulator":"SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED",
    "native-device":"SOURCE_VERIFIED_SINGLE_GO_RUNTIME_APPLE_SLICE_BUILT_NOT_ACCEPTED",
    "native-assemble":"PASS_ASSEMBLED_TWO_QUALIFIED_SLICES_NOT_APP_ACCEPTANCE",
}
PIN = re.compile(r"[0-9a-f]{64}")
GIT_PIN = re.compile(r"[0-9a-f]{40}")

def require(value, why):
    if not value:
        raise ValueError(why)

def unique(rows):
    result = {}
    for key, value in rows:
        require(key not in result, "duplicate_json_key:" + key)
        result[key] = value
    return result

def decode(raw):
    return json.loads(raw, object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite_json")))

def relative(value):
    require(isinstance(value, str) and len(value) <= 4096 and value
            and not value.startswith("/") and "\\" not in value and "\0" not in value,
            "bounded_relative_name")
    parts = value.split("/")
    require(all(x not in ("", ".", "..") for x in parts)
            and str(PurePosixPath(value)) == value, "canonical_relative_name")
    return Path(*parts)

def identity(st):
    return {k: getattr(st,k) for k in ("st_dev","st_ino","st_mode","st_nlink",
            "st_uid","st_gid","st_size","st_mtime_ns","st_ctime_ns")}

def physical_directory(path):
    path = Path(path)
    require(path.is_absolute() and str(path) == os.path.normpath(str(path)),
            "canonical_physical_directory")
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for name in path.parts[1:]:
            child = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        answer, fd = fd, None
        return answer
    finally:
        if fd is not None:
            os.close(fd)

def file_ref(path, *, maximum=2*GIB, pulse=lambda: None):
    path = Path(path)
    parent = physical_directory(path.parent)
    try:
        named = os.stat(path.name, dir_fd=parent, follow_symlinks=False)
        require(stat.S_ISREG(named.st_mode) and named.st_uid == os.getuid()
                and named.st_nlink == 1 and 0 <= named.st_size <= maximum,
                "bounded_owned_single_link_file:" + str(path))
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW, dir_fd=parent)
        result = hashlib.sha256()
        count = 0
        with os.fdopen(fd,"rb") as stream:
            require(identity(os.fstat(stream.fileno())) == identity(named), "opened_file_identity")
            while True:
                pulse()
                part = stream.read(MIB)
                if not part:
                    break
                count += len(part)
                require(count <= maximum, "streamed_file_limit")
                result.update(part)
            require(identity(os.fstat(stream.fileno())) == identity(named), "open_file_drift")
        require(identity(os.stat(path.name,dir_fd=parent,follow_symlinks=False)) == identity(named)
                and count == named.st_size, "named_file_drift")
        return {"path":str(path),"bytes":count,"sha256":result.hexdigest(),
                "mode":stat.S_IMODE(named.st_mode),"metadata":identity(named)}
    finally:
        os.close(parent)

def read_ref(root, row, *, body=False, maximum=2*GIB, pulse=lambda:None):
    require(isinstance(row,dict) and set(row) == {"relativePath","bytes","sha256","mode"}
            and type(row["bytes"]) is int and 0 <= row["bytes"] <= maximum
            and PIN.fullmatch(row["sha256"]) and type(row["mode"]) is int,
            "exact_relative_input_ref")
    path = Path(root) / relative(row["relativePath"])
    current = file_ref(path, maximum=maximum, pulse=pulse)
    require(all(current[k] == row[k] for k in ("bytes","sha256","mode")), "input_pin:" + str(path))
    if not body:
        return current
    require(current["bytes"] <= 16*MIB, "small_body_read_only")
    raw = path.read_bytes()
    require(len(raw) == current["bytes"] and hashlib.sha256(raw).hexdigest() == current["sha256"]
            and identity(path.lstat()) == current["metadata"], "single_body_read_changed")
    return raw

def write_bytes(path, data, mode=0o600):
    path = Path(path)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    parent = physical_directory(path.parent)
    try:
        require(os.fstat(parent).st_uid == os.getuid(), "owned_write_parent")
        fd = os.open(path.name, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, mode, dir_fd=parent)
        with os.fdopen(fd,"wb") as stream:
            os.fchmod(stream.fileno(),mode)
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
    finally:
        os.close(parent)

def write_json(path, value):
    write_bytes(path,(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n").encode())
    return file_ref(path)

def copy_ref(source, destination, *, pulse=lambda:None):
    before = file_ref(source,pulse=pulse)
    destination = Path(destination)
    destination.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    require(destination.parent.resolve() == destination.parent, "copy_parent_physical")
    incoming = os.open(source,os.O_RDONLY|os.O_NOFOLLOW)
    outgoing = os.open(destination,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,before["mode"])
    with os.fdopen(incoming,"rb") as src,os.fdopen(outgoing,"wb") as dst:
        require(identity(os.fstat(src.fileno())) == before["metadata"], "copy_source_open_changed")
        os.fchmod(dst.fileno(),before["mode"])
        while True:
            pulse()
            block = src.read(MIB)
            if not block:
                break
            dst.write(block)
        dst.flush()
        os.fsync(dst.fileno())
        require(identity(os.fstat(src.fileno())) == before["metadata"], "copy_source_drift")
    require(file_ref(source,pulse=pulse) == before, "copy_named_source_changed")
    after = file_ref(destination,pulse=pulse)
    require(all(after[k] == before[k] for k in ("bytes","sha256","mode")), "whole_copy_changed")
    return after

def validate_local_lease(lease, context, parent_pid, child_pid):
    require(lease["state"] == "running" and lease["pid"] == parent_pid
            and lease["child_pid"] == child_pid
            and lease["agent_id"] == "agent-bc10560256ee437394aa77e792b6e09a"
            and lease["conversation_id"] == "conv-49d39a71127443fc99200a3cd6820598"
            and lease["run"] == "chat-20bca8bc593841bfb2c54901c79e8fc3"
            and lease["configuration_sha256"] == context["localConfigurationSHA256"]
            and lease["producer_source_commit"] == context["producerSourceCommit"]
            and lease["estimate_incremental_bytes"] == 10*GIB
            and lease["estimate_incremental_memory_bytes"] == 3*GIB,
            "actual_local_owner_lease_and_monitored_child")

def admit(context_path, context_sha, binding_path, binding_sha, phase, control):
    require(sys.version_info[:2] == (3,12), "actual_python312_required")
    require(platform.system() == "Darwin" and platform.machine() == "arm64",
            "actual_apple_silicon_host_required")
    require(phase in PHASES, "fixed_native_phase_required")
    for path, pin in ((context_path,context_sha),(binding_path,binding_sha)):
        require(PIN.fullmatch(pin) and file_ref(path,maximum=2*MIB)["sha256"] == pin,
                "whole_runtime_binding_required")
    context, binding = decode(Path(context_path).read_bytes()),decode(Path(binding_path).read_bytes())
    require(binding["schema"] == "pinkha-current-local-native-binding-v1"
            and binding["readyToExecute"] is True and binding["maximumInvocations"] == 1
            and isinstance(binding["rootWindow"],str) and binding["rootWindow"]
            and binding["minimumFreeBytesBeforeNative"] == 24*GIB
            and binding["concurrentGrowthReserveBytes"] == 512*MIB
            and binding["goJobs"] == 2 and (os.cpu_count() or 1) >= 2,
            "root_bound_original_cold_native_window")
    require(context["schema"] == "pinkha-current-native-local-context-v1"
            and context["executionKind"] == "owned-local-apple-host"
            and binding["schema"] == "pinkha-current-local-native-binding-v1"
            and not any(k.startswith("GITHUB_") or k == "RUNNER_TEMP" for k in os.environ),
            "explicit_local_identity_without_hosted_environment")
    require(context["producerSourceCommit"] == binding["producerSourceCommit"]
            and GIT_PIN.fullmatch(context["producerSourceCommit"])
            and GIT_PIN.fullmatch(context["anytypeConsumerCommit"])
            and context["anytypeConsumerCommit"] == binding["anytypeConsumerCommit"]
            and context["runnerUID"] == os.getuid() and context["runnerGID"] == os.getgid()
            and context["hostname"] == platform.node()
            and context["platform"] == platform.system()
            and context["architecture"] == platform.machine()
            and context["pythonExecutable"] == str(Path(sys.executable).resolve())
            and context["pythonVersion"] == platform.python_version()
            and context["developerDir"] == "/Applications/Xcode.app/Contents/Developer"
            and context["expectedXcodeVersion"] == "Xcode 27.0\nBuild version 27A266a"
            and context["sourceManifestSHA256"] == binding["source"]["manifest"]["sha256"]
            and context["sourceManifestSHA256"] != E305_MANIFEST_SHA,
            "observed_local_host_and_published_source")
    workspace = Path(context["workspaceRoot"])
    require(workspace.parent == Path("/Users/m1/builds")
            and workspace.name.startswith("pinkha-noga-unified-native-49d39a71-")
            and re.fullmatch(r"[a-z0-9-]+",context["runId"])
            and context["runAttempt"] == "1" and context["job"] == "local-unified-native",
            "bounded_owned_local_namespace")
    runroot = workspace / "native-run"
    require(context["runRoot"] == str(runroot) and control == runroot / "controls"
            and Path(__file__).resolve().parent == control
            and Path(context_path)==runroot/"context.json"
            and Path(binding_path)==runroot/"binding.json", "fixed_run_control_namespace")
    lease_path = Path(context["leasePath"])
    require(lease_path.parent == Path("/Users/m1/.local/state/mac-storage/leases")
            and re.fullmatch(r"[A-Za-z0-9_.-]+\.json",lease_path.name),"original_local_lease_path")
    ref = file_ref(lease_path,maximum=2*MIB)
    raw_lease = lease_path.read_bytes()
    require(len(raw_lease) == ref["bytes"] and hashlib.sha256(raw_lease).hexdigest() == ref["sha256"]
            and identity(lease_path.lstat()) == ref["metadata"], "stable_local_lease_observation")
    validate_local_lease(decode(raw_lease), context, os.getppid(), os.getpid())
    for field, leaf in (("inputsRoot","inputs"),("sourceRoot","source"),("phasesRoot","phases"),
                        ("ownerDirectory","owner")):
        require(context[field] == str(runroot/leaf), "fixed_run_role:" + field)
    for path in (workspace,runroot,control,Path(context["inputsRoot"]),
                 Path(context["phasesRoot"]),Path(context["ownerDirectory"])):
        fd = physical_directory(path)
        try:
            require(os.fstat(fd).st_uid == os.getuid(), "actual_owned_local_directory")
        finally:
            os.close(fd)
    owner = decode(read_ref(runroot,binding["ownerRef"],body=True,maximum=64*1024))
    require(owner["runId"] == context["runId"] and owner["runAttempt"] == context["runAttempt"]
            and owner["job"] == context["job"] and owner["producerSourceCommit"] == context["producerSourceCommit"]
            and owner["rootWindow"] == binding["rootWindow"] and owner["cancelInProgress"] is False
            and owner["sourceManifestSHA256"] == context["sourceManifestSHA256"]
            and owner["startedAt"] <= time.time() < owner["deadlineAt"]
            and owner["deadlineAt"] - owner["startedAt"] == 20400
            and owner["nativePhaseOrder"] == list(PHASES)
            and owner["maximumNativeSequences"] == 1 and owner["controllerPID"] == os.getpid(),
            "one_original_local_owner")
    require(runroot.stat().st_dev == Path("/System/Volumes/Data").stat().st_dev,
            "original_native_Data_volume_is_actual_run_volume")
    context["ownerDeadlineEpoch"] = owner["deadlineAt"]
    context["ownerRef"] = binding["ownerRef"]
    require(binding["controls"] and set(binding["controls"]) == set(binding["requiredControlNames"]),
            "complete_published_control_set")
    for name, row in binding["controls"].items():
        require(relative(name).parts == (name,) and row["relativePath"] == name, "flat_control_name")
        read_ref(control,row,maximum=2*MIB)
    require(file_ref(Path(context_path),maximum=2*MIB)["sha256"] == context_sha
            and file_ref(Path(binding_path),maximum=2*MIB)["sha256"] == binding_sha,
            "runtime_binding_drift")
    index = PHASES.index(phase)
    predecessor = None
    if index:
        prior = Path(context["phasesRoot"])/PHASES[index-1]/"evidence/receipt.json"
        ref = file_ref(prior,maximum=8*MIB)
        predecessor = decode(prior.read_bytes())
        require(predecessor["status"] == STATUS[PHASES[index-1]]
                and predecessor["sourceManifestSHA256"] == context["sourceManifestSHA256"]
                and predecessor["bindingSHA256"] == binding_sha
                and predecessor["ownerRef"] == binding["ownerRef"]
                and predecessor["allKnownGroupsClosed"] is True
                and predecessor["firstFailure"] is None,
                "actual_same_run_predecessor_closed")
        closure_path=prior.parent.parent/"phase-closure.json"
        closure_ref=file_ref(closure_path,maximum=16*MIB)
        closure=decode(closure_path.read_bytes())
        require(closure["status"]=="PASS_NATIVE_PHASE_AND_ORIGINAL_COLLECTION"
                and closure["bindingSHA256"]==binding_sha and closure["ownerRef"]==binding["ownerRef"]
                and closure["producerReceipt"]==ref and closure["allKnownGroupsClosed"] is True
                and closure["firstFailure"] is None,"complete_actual_predecessor_original_collection")
        predecessor = {"receipt":ref,"value":predecessor,"closure":closure,"closureRef":closure_ref}
    out = Path(context["phasesRoot"])/phase
    require(not out.exists() and not out.is_symlink(), "phase_replay_forbidden")
    free = shutil.disk_usage(runroot).free
    require(free >= 24*GIB, "original_fresh24GiB_native_admission")
    out.mkdir(mode=0o700)
    (out/"evidence").mkdir(mode=0o700)
    write_json(Path(context["ownerDirectory"])/(phase+".claim.json"),{
        "phase":phase,"bindingSHA256":binding_sha,"contextSHA256":context_sha,
        "runId":context["runId"],"attempt":context["runAttempt"],"claimedAt":time.time(),
        "maximumInvocations":1,"freeBytes":free})
    return context,binding,out,predecessor

def source_contract(context,binding,pulse=lambda:None):
    inputs=Path(context["inputsRoot"])
    selection=binding["source"]
    raw=read_ref(inputs,selection["manifest"],body=True,maximum=2*MIB,pulse=pulse)
    manifest=decode(raw)
    modes=decode(read_ref(inputs,selection["modes"],body=True,maximum=2*MIB,pulse=pulse))
    require(manifest["schemaVersion"] == 1
            and manifest["purpose"] == "ONE_GO_RUNTIME_HEART_ANY_APPLE_LIBRARY"
            and set(manifest["sourcePins"]) == {"heart","any","sdk","sync"}
            and all(GIT_PIN.fullmatch(x) for x in manifest["sourcePins"].values())
            and len(manifest["files"]) == selection["expectedFiles"] == 5199
            and set(modes) == set(manifest["files"])
            and all(v in (0o600,0o644,0o700,0o755) for v in modes.values())
            and selection["componentCounts"] == {"any":1745,"heart":2871,"sync":581,"workspace":2},
            "complete_current_5199_source_contract")
    counts={"any":0,"heart":0,"sync":0,"workspace":0}
    for name,row in manifest["files"].items():
        relative(name)
        require(set(row)=={"bytes","sha256"} and type(row["bytes"]) is int
                and 0<=row["bytes"]<=16*MIB and PIN.fullmatch(row["sha256"]),
                "finite_source_member")
        prefix=name.split("/")[0]
        if prefix in ("any","heart","sync"):
            counts[prefix]+=1
        else:
            require(name in ("go.work","go.work.sum"),"fixed_workspace_source")
            counts["workspace"]+=1
    require(counts==selection["componentCounts"],"actual_full_membership_counts")
    require("sourceComposition" in selection and selection["sourceComposition"]
            and selection["heartTree"] == "a9b0538a149ab60eabc3c95361857566905e83e6"
            and manifest["currentColdNativeSourceComposition"]["sourceAuthority"]==selection["sourceComposition"]
            and selection["sourceComposition"]["newNativeGitParent"] == "16c5d90bd3393dd19eac8e6f1a69875ea12e45d1"
            and selection["sourceComposition"]["newNativeGitCommit"] == "de1ac2132439604a3e62fe141f8a1f781181afc5",
            "explicit_real_native_git_parent_and_commit")
    any_map_path=Path(context["runRoot"])/"native-source-map.original.json"
    any_ref=file_ref(any_map_path,maximum=2*MIB,pulse=pulse)
    require(any_ref["bytes"]==1186360 and any_ref["sha256"]
            =="8c84c1067a647be68a4aa2e40e79baab54b22a73257debc213c1ec26fd6f90b0",
            "exact_published_current_unified5199_map")
    any_map=decode(any_map_path.read_bytes())
    require(any_map["files"]==manifest["files"] and any_map["modes"]==modes
            and any_map["nativeGitCommit"] == "de1ac2132439604a3e62fe141f8a1f781181afc5"
            and any_map["nativeGitParent"] == "16c5d90bd3393dd19eac8e6f1a69875ea12e45d1"
            and any_map["nativeGitTree"] == "fe4adb1ab95c5134fbc895e2a8c849374a1ac85e"
            and manifest["sourcePins"] == {k:any_map["nativeGitCommit"] for k in ("any","heart","sdk","sync")}
            and hashlib.sha256(raw).hexdigest()=="c9a31bf12738ceef15a6dcad9f2ff0ed4ff6f0a2a0e9b07611d58da22ec35742",
            "whole_current_manifest_and_modes_equal_published_real_native_git")
    return raw,manifest,modes

def verify_source(source,manifest,modes,manifest_sha,extras=None,pulse=lambda:None):
    extras=extras or {}
    require(not set(extras).intersection(manifest["files"]), "dependency_overwrites_source")
    expected={**manifest["files"],**extras}
    names=set()
    for directory,dirs,files in os.walk(source,followlinks=False):
        pulse()
        for name in dirs:
            p=Path(directory)/name
            require(stat.S_ISDIR(p.lstat().st_mode) and p.resolve()==p,"physical_source_directory")
        for name in files:
            p=Path(directory)/name
            rel=p.relative_to(source).as_posix()
            require(rel not in names,"source_name_collision")
            names.add(rel)
            if rel=="source-manifest.json":
                require(file_ref(p,pulse=pulse)["sha256"]==manifest_sha,"source_manifest_changed")
                continue
            require(rel in expected,"extra_source_file:"+rel)
            current=file_ref(p,maximum=16*MIB if rel in manifest["files"] else 2*GIB,pulse=pulse)
            require(all(current[k]==expected[rel][k] for k in ("bytes","sha256"))
                    and (rel not in modes or current["mode"]==modes[rel]),"source_changed:"+rel)
    require(names==set(expected)|{"source-manifest.json"},"complete_source_inventory")
    return {"files":len(manifest["files"]),"extraNativeLibraries":len(extras),
            "sourceManifestSHA256":manifest_sha,"sourceModesVerified":len(modes)}

def materialize(context,binding,out,budget):
    pulse=budget.check_live
    raw,manifest,modes=source_contract(context,binding,pulse)
    source=Path(context["sourceRoot"])
    require(not source.exists() and not source.is_symlink(),"fresh_single_source_materialization")
    inputs=Path(context["inputsRoot"])
    s=binding["source"]
    old=decode(read_ref(inputs,s["baseManifest"],body=True,maximum=2*MIB,pulse=pulse))
    e305=decode(read_ref(inputs,s["e305Manifest"],body=True,maximum=2*MIB,pulse=pulse))
    overlay=decode(read_ref(inputs,s["e305Overlay"],body=True,maximum=16*MIB,pulse=pulse))
    delta=decode(read_ref(inputs,s["deltaIndex"],body=True,maximum=4*MIB,pulse=pulse))
    require(s["baseManifest"]["sha256"]==BASE_MANIFEST_SHA
            and s["e305Manifest"]["sha256"]==E305_MANIFEST_SHA
            and s["e305Overlay"]["sha256"]==E305_OVERLAY_SHA
            and overlay["baseManifestSHA256"]==BASE_MANIFEST_SHA
            and overlay["newManifestSHA256"]==E305_MANIFEST_SHA
            and len(old["files"])==4868 and len(e305["files"])==4930,
            "original_8ac_to_e305_materialization_chain")
    require(delta["schema"]=="pinkha-native-e305-to-current-delta-v1"
            and delta["beforeManifestSHA256"]==E305_MANIFEST_SHA
            and delta["afterManifestSHA256"]==context["sourceManifestSHA256"]
            and delta["deleted"]==[] and set(e305["files"])<=set(manifest["files"]),
            "preserving_current_source_delta")
    changes=delta["files"]
    wanted={n for n in manifest["files"] if e305["files"].get(n)!=manifest["files"][n]}
    require(wanted<=set(changes)<=set(manifest["files"]),"complete_exact_changed_path_set")
    for name,row in changes.items():
        require(row["before"]==e305["files"].get(name) and row["after"]==manifest["files"][name]
                and row["mode"]==modes[name]
                and (row["beforeMode"] in (0o600,0o644,0o700,0o755) if row["before"] is not None
                     else row["beforeMode"] is None),"whole_delta_preimage_and_afterimage")
        require(name in wanted or row["beforeMode"]!=row["mode"],"actual_mode_only_delta_required")
    archive_ref=read_ref(inputs,s["deltaArchive"],pulse=pulse)
    payloads=out/"delta-payloads"
    payloads.mkdir(mode=0o700)
    seen=set()
    total=0
    with tarfile.open(archive_ref["path"],"r:gz") as tar:
        for member in tar:
            pulse()
            name=member.name
            require(member.isfile() and name not in seen and name in changes
                    and member.size==changes[name]["after"]["bytes"]
                    and member.mode&0o777==modes[name],"exact_delta_archive_member")
            relative(name)
            seen.add(name)
            total+=member.size
            require(total<=64*MIB,"finite_current_delta_expansion")
            data=tar.extractfile(member).read(member.size+1)
            require(len(data)==member.size and hashlib.sha256(data).hexdigest()
                    ==changes[name]["after"]["sha256"],"delta_payload_hash")
            write_bytes(payloads/name,data,modes[name])
    require(seen==set(changes)
            and file_ref(archive_ref["path"],pulse=pulse)==archive_ref,"complete_delta_archive_unchanged")
    base=read_ref(inputs,s["baseArchive"],pulse=pulse)
    require(base["sha256"]==BASE_ARCHIVE_SHA,"original_base_archive")
    source.mkdir(mode=0o700)
    seen=set()
    wrote=set()
    def output(name,data,mode):
        if name in changes:
            require(changes[name]["beforeMode"]==mode
                    if name in e305["files"] else changes[name]["beforeMode"] is None,
                    "actual_e305_source_mode_preimage")
            data=(payloads/name).read_bytes()
            mode=modes[name]
        require(len(data)==manifest["files"][name]["bytes"]
                and hashlib.sha256(data).hexdigest()==manifest["files"][name]["sha256"]
                and mode==modes[name],"composed_source_whole_body")
        write_bytes(source/name,data,mode)
        wrote.add(name)
    with tarfile.open(base["path"],"r:gz") as tar:
        for member in tar:
            pulse()
            name=member.name
            require(member.isfile() and name not in seen
                    and name in set(old["files"])|{"source-manifest.json"},"original_base_member")
            relative(name)
            seen.add(name)
            require(member.size<=16*MIB,"bounded_original_source")
            data=tar.extractfile(member).read(member.size+1)
            require(len(data)==member.size,"original_member_size")
            if name=="source-manifest.json":
                require(hashlib.sha256(data).hexdigest()==BASE_MANIFEST_SHA,"base_embedded_manifest")
                continue
            require(member.size==old["files"][name]["bytes"]
                    and hashlib.sha256(data).hexdigest()==old["files"][name]["sha256"],
                    "whole_original_source")
            mode=member.mode&0o777
            if name in overlay["files"]:
                row=overlay["files"][name]
                require(row["before"]==old["files"][name],"e305_original_preimage")
                data=base64.b64decode(row["base64"],validate=True)
                mode=row["mode"]
            elif name in overlay["anyModes"]:
                mode=overlay["anyModes"][name]
            require(len(data)==e305["files"][name]["bytes"]
                    and hashlib.sha256(data).hexdigest()==e305["files"][name]["sha256"],
                    "actual_e305_intermediate")
            output(name,data,mode)
    require(seen==set(old["files"])|{"source-manifest.json"}
            and file_ref(base["path"],pulse=pulse)==base,"complete_original_base")
    for name,row in overlay["files"].items():
        if row["before"] is not None:
            continue
        pulse()
        require(name not in old["files"] and name not in wrote,"original_addition_collision")
        data=base64.b64decode(row["base64"],validate=True)
        require(len(data)==e305["files"][name]["bytes"]
                and hashlib.sha256(data).hexdigest()==e305["files"][name]["sha256"],
                "original_e305_addition")
        output(name,data,row["mode"])
    require(wrote==set(e305["files"]),"complete_e305_preimage_set")
    for name in sorted(set(manifest["files"])-set(e305["files"])):
        pulse()
        output(name,(payloads/name).read_bytes(),modes[name])
    write_bytes(source/"source-manifest.json",raw)
    verification=verify_source(source,manifest,modes,context["sourceManifestSHA256"],pulse=pulse)
    return {"sourceVerification":verification,"sourceComposition":s["sourceComposition"],
            "baseArchive":base,"deltaArchive":archive_ref,"deltaIndex":s["deltaIndex"],
            "sourceFilesVerified":len(manifest["files"]),"sourceModes":modes,
            "sourceUnchanged":True,"childrenStarted":0}
