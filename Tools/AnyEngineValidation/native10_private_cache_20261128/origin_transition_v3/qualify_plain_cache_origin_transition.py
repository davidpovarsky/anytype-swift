#!/usr/bin/env python3
"""One source-pinned f9 group for the fixed plain-cache v3 byte admission.
Writes only the new evidence namespace. Root owns installation and dispatch.
"""
import hashlib, json, os, resource, signal, stat, sys, time, types

PREP = "/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1"
CALLER = PREP + "/qualify_plain_cache_origin_transition.py"
WRAPPER = PREP + "/plain_cache_origin_transition_pipe.py"
WRAPPER_BYTES = 17143
WRAPPER_SHA = "4e43c092049a671ec3649118fc54a5fd263259ebdc4db93a2eed49909383789f"
OUTPUT = "/mnt/development/projects/evidence/pinkha-w1-plain-cache-origin-v2-20261128-attempt2"
RUNNER = "/mnt/development/projects/worktrees/anytype-cutover-final-20261127/Tools/TorahNativeOperations/legacy_cutover/owned_swift_commands.py"
RUNNER_BYTES = 9527
RUNNER_SHA = "f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56"
FLAGS = os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC

def need(ok,message):
    if not ok: raise RuntimeError(message)

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True)+"\n").encode("ascii")

def identity(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def bootstrap():
    # The one helper is pinned before importing any of its functions. A full
    # component-wise physical read is repeated by its admitted reader below.
    need(os.path.realpath(WRAPPER) == WRAPPER,"physical fixed wrapper path")
    fd = os.open(WRAPPER,FLAGS)
    try:
        st = os.fstat(fd); before = identity(st)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
             stat.S_IMODE(st.st_mode) == 0o600 and st.st_size == WRAPPER_BYTES,"fixed wrapper shape")
        chunks,count = [],0
        while count <= WRAPPER_BYTES:
            data = os.read(fd,min(65536,WRAPPER_BYTES+1-count))
            if not data: break
            chunks.append(data); count += len(data)
        raw = b"".join(chunks)
        need(count == WRAPPER_BYTES and hashlib.sha256(raw).hexdigest() == WRAPPER_SHA and
             identity(os.fstat(fd)) == before and
             identity(os.stat(WRAPPER,follow_symlinks=False)) == before,"whole unchanged wrapper source")
    finally:
        os.close(fd)
    module = types.ModuleType("fixed_origin_pipe")
    module.__file__ = WRAPPER
    exec(compile(raw,WRAPPER,"exec",dont_inherit=True),module.__dict__)
    return module

def main():
    began = time.monotonic()
    deadline = began+60
    helper = None
    original_inputs = None
    root_identity = None
    rows = []
    outcome = {"schema":"pinkha-fixed-origin-v3-owned-caller-v1","status":"FAIL",
               "ownedOutputCreated":False,"declaredOwnedGroupCommands":1,"declaredByteAdmissionChildren":1,"goInvocations":0,
               "mounts":0,"cacheWrites":0,"oldRunRootsRead":False}
    exit_code = 1
    def tick():
        if time.monotonic() >= deadline: raise TimeoutError("60-second origin caller observation deadline")
    def retention_tick():
        if time.monotonic() >= began+85: raise TimeoutError("bounded original group cleanup/retention deadline")
    def output_scope(timing=True):
        if timing: tick()
        parent,bound = helper.owned_directory(OUTPUT)
        allocated = 0
        names = []
        try:
            need(bound == root_identity,"same newly-owned output root")
            allocated += os.fstat(parent).st_blocks*512
            with os.scandir(parent) as it:
                for item in it:
                    if timing: tick()
                    need(len(names) < 2 and item.name in ("command","result.json"),"closed output root names")
                    names.append(item.name)
            for name in names:
                st = os.stat(name,dir_fd=parent,follow_symlinks=False)
                if name == "result.json":
                    need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
                         stat.S_IMODE(st.st_mode) == 0o600 and st.st_size <= 32768,"bounded caller receipt")
                    allocated += st.st_blocks*512
                    continue
                sub,sub_id = helper.owned_directory(OUTPUT+"/command")
                try:
                    allocated += os.fstat(sub).st_blocks*512
                    children = []
                    allowed = {"original.log":65536,"started.json":32768,"result.json":32768,
                               "origin-stdout.json":32768,"origin-stderr.log":8192,"child-result.json":32768}
                    with os.scandir(sub) as it:
                        for item in it:
                            if timing: tick()
                            need(len(children) < 6 and item.name in allowed,"bounded exact command artifact names")
                            children.append(item.name)
                    for child in children:
                        child_st = os.stat(child,dir_fd=sub,follow_symlinks=False)
                        need(stat.S_ISREG(child_st.st_mode) and child_st.st_nlink == 1 and
                             child_st.st_dev == helper.DEVICE and child_st.st_uid == 0 and
                             stat.S_IMODE(child_st.st_mode) == 0o600 and
                             child_st.st_size <= allowed[child],"bounded owned command artifact")
                        allocated += child_st.st_blocks*512
                    need(identity(os.fstat(sub))[:5] == sub_id,"same command directory")
                finally: os.close(sub)
            need(identity(os.fstat(parent))[:5] == root_identity,"same output directory")
        finally: os.close(parent)
        need(allocated <= helper.OUTPUT_CAP,"256KiB complete evidence allocation cap")
        return allocated
    def observe():
        try:
            tick()
            output_scope()
            helper.check_records(original_inputs.values(),tick)
            return None
        except BaseException as error:
            return type(error).__name__+": "+str(error)[:1024]
    def save(path,value):
        helper.retain(str(path),canonical(value),32768,retention_tick)
    def digest(path):
        return helper.read_file(str(path),65536,retention_tick)[1]["sha256"]
    try:
        os.umask(0o077)
        resource.setrlimit(resource.RLIMIT_CORE,(0,0))
        resource.setrlimit(resource.RLIMIT_FSIZE,(65536,65536))
        resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
        resource.setrlimit(resource.RLIMIT_CPU,(60,65))
        need(os.geteuid() == 0 and sys.flags.isolated and sys.dont_write_bytecode and
             not sys.flags.optimize and os.path.abspath(__file__) == CALLER and sys.argv[1:] == [],
             "fixed isolated caller entry")
        helper = bootstrap()
        original_inputs = helper.input_records(tick)
        need((original_inputs["pipeSource"]["bytes"],original_inputs["pipeSource"]["sha256"]) ==
             (WRAPPER_BYTES,WRAPPER_SHA),"caller pins exact imported wrapper")
        raw,runner_record = helper.read_file(RUNNER,RUNNER_BYTES,tick,
                                            (RUNNER,RUNNER_BYTES,RUNNER_SHA),private=False)
        need(runner_record == original_inputs["runner"],"same exact unchanged f9 source")
        runner = types.ModuleType("fixed_original_f9")
        runner.__file__ = RUNNER
        exec(compile(raw,RUNNER,"exec",dont_inherit=True),runner.__dict__)
        runner.install_interrupt_handlers()
        parent_path,name = OUTPUT.rsplit("/",1)
        parent = helper.physical_directory(parent_path,tick)
        root_fd = None
        try:
            os.mkdir(name,0o700,dir_fd=parent)
            outcome["ownedOutputCreated"] = True
            root_fd = os.open(name,helper.DIR_FLAGS,dir_fd=parent)
            os.fchown(root_fd,0,0); os.fchmod(root_fd,0o700)
            st = os.fstat(root_fd)
            need(stat.S_ISDIR(st.st_mode) and st.st_dev == helper.DEVICE and
                 st.st_uid == st.st_gid == 0 and stat.S_IMODE(st.st_mode) == 0o700,"new owned evidence root")
            root_identity = identity(st)[:5]
            os.fsync(parent)
        finally:
            if root_fd is not None: os.close(root_fd)
            os.close(parent)
        argv = helper.launch_argv(original_inputs["python"]["path"],
                                  (WRAPPER,WRAPPER_BYTES,WRAPPER_SHA),["--capture-once"])
        environment = {"PATH":"/usr/bin:/bin","LC_ALL":"C.UTF-8"}
        log,row = runner.run(OUTPUT+"/command",argv,OUTPUT,environment,50,
                            observe,save,digest,rows)
        tick()
        need(len(rows) == 1 and row is rows[0] and row.get("exitCode") == 0 and
             row.get("processGroupAbsent") is True and row.get("forcedCleanup") is False and
             row.get("signals") == [] and row.get("cleanupErrors") == [] and
             row.get("stopReason") is None and not row.get("retentionError") and
             row.get("unreapedLeaderDuringGroupCleanup") is True,"normal original f9 owned-group closure")
        artifacts = {}
        raw_artifacts = {}
        for name,cap in (("started.json",32768),("result.json",32768),("original.log",65536),
                         ("child-result.json",32768),("origin-stdout.json",32768),("origin-stderr.log",8192)):
            raw_artifacts[name],artifacts[name] = helper.read_file(OUTPUT+"/command/"+name,cap,tick)
        started = helper.strict_json(raw_artifacts["started.json"])
        retained_row = helper.strict_json(raw_artifacts["result.json"])
        child = helper.strict_json(raw_artifacts["child-result.json"])
        origin = helper.strict_json(raw_artifacts["origin-stdout.json"])
        log_result = helper.strict_json(raw_artifacts["original.log"])
        need(started["pid"] == row["pid"] and started["argv"] == argv and started["cwd"] == OUTPUT and
             retained_row == row and artifacts["original.log"]["sha256"] == row["logSHA256"],
             "exact f9 started/result/log joins")
        need(child["schema"] == "pinkha-fixed-origin-pipe-v1" and
             child["status"] == log_result["status"] == "PASS_PIPE_CHILD_NORMAL_NOT_OUTER_ACCEPTANCE" and
             child["childExitCode"] == 0 and child["childReaped"] is True and
             child["signals"] == [] and child["cleanupErrors"] == [] and
             child["stdoutComplete"] is True and child["stderrComplete"] is True and
             child["pipeEOF"] == {"stdout":True,"stderr":True} and
             child["pipeBytesObserved"] == {"stdout":len(raw_artifacts["origin-stdout.json"]),"stderr":0} and
             child["limits"] == helper.CHILD_LIMITS and
             child["loaderSHA256"] == hashlib.sha256(helper.LOADER.encode("utf-8")).hexdigest() and
             child["inputs"] == original_inputs and not raw_artifacts["origin-stderr.log"],
             "whole normal bounded pipe child closure")
        need(child["wrapper"]["pid"] == child["wrapper"]["pgid"] == child["wrapper"]["sid"] == row["pid"] and
             child["child"]["ppid"] == row["pid"] and
             child["child"]["pgid"] == child["child"]["sid"] == row["pid"] and
             child["argv"] == helper.child_argv(original_inputs["python"]["path"]),
             "one nested child in the original owned group")
        need(child["stdout"] == artifacts["origin-stdout.json"] and
             child["stderr"] == artifacts["origin-stderr.log"] and
             log_result["childResult"] == artifacts["child-result.json"],"exact retained pipe artifact identities")
        outcome.update(actualOwnedGroupCommands=len(rows),actualByteAdmissionChildren=1)
        need(origin.get("schema") == "pinkha-new-plain-go-cache-origin-admission-v3" and
             origin.get("status") == "PASS_READONLY_PLAIN_COPY_BYTE_AND_EXACT_METADATA_ADMISSION_V3" and
             origin["counts"] == {"before":6513,"after":6513,"hashedBytes":347876210,"hashedFiles":5742},
             "whole fixed byte-admission count/result")
        for target,role in (("librarySource","library"),("observationSummary","observation"),
                            ("metadataMap","metadataMap"),("observerSource","observer"),("custody","custody"),
                            ("observerDirectoryTransition","observerDirectoryTransition")):
            need(origin[target] == original_inputs[role],"child actual public input pin: "+role)
        for key in ("all6513CurrentTenFieldsExact","all6513OldNineNonAtimeFieldsExact",
                    "all5742WholeFileSHA256Exact","allCurrentCopyMetadataAndXattrsUnchanged",
                    "onlyExplicitAtimeTransitionsApplied","inputsBeforeAfterExact"):
            need(origin[key] is True,"complete origin obligation: "+key)
        helper.check_records(original_inputs.values(),tick)
        allocated = output_scope()
        outcome.update(status="PASS_EXACT_ORIGIN_BYTE_ADMISSION_OWNED_GROUP",
            originalInputs=original_inputs,commands=rows,childUsage=child["childUsage"],
            artifacts=artifacts,originReceipt=artifacts["origin-stdout.json"],
            actualOriginCounts=origin["counts"],inputsBeforeAfterExact=True,
            observerDirectoryTransitionValidation=origin["observerDirectoryTransitionValidation"],
            allOwnedGroupsPositivelyAbsent=True,allocatedBytesBeforeFinalReceipt=allocated,
            observationTransport="Exact provider-delivered 1898-byte summary without its stripped final LF; no reserialization.",
            fixedOriginReceiptInstallation="Root may copy qualified exact stdout to fixed PREP separately; this caller writes only its own evidence.",
            noNativeOrCompilerRelease=True)
        exit_code = 0
    except BaseException as error:
        outcome.update(status="FAIL",error={"type":type(error).__name__,"message":str(error)[:2048]},
                       commands=rows)
    finally:
        outcome["seconds"] = time.monotonic()-began
        outcome["originalRunnerUnchanged"] = True
        if helper is not None and root_identity is not None:
            try:
                allocated = output_scope(False)
                raw = canonical(outcome)
                need(len(raw) <= 32768,"bounded caller terminal receipt")
                block = max(4096,os.statvfs(OUTPUT).f_frsize)
                reservation = 2*((len(raw)+block-1)//block*block)+2*block
                need(allocated+reservation <= helper.OUTPUT_CAP,"reserved final receipt allocation")
                terminal = helper.retain(OUTPUT+"/result.json",raw,32768,retention_tick)
                allocated_after = output_scope(False)
                helper.check_records(original_inputs.values(),retention_tick)
                if exit_code == 0: tick()
                sys.stdout.buffer.write(canonical({"schema":outcome["schema"],
                    "status":outcome["status"],"terminalReceipt":terminal,
                    "allocatedBytesAfterFinalReceipt":allocated_after,
                    "outerProcessExitCode":exit_code,"qualified":exit_code == 0}))
                sys.stdout.buffer.flush()
            except BaseException as error:
                exit_code = 1
                sys.stdout.buffer.write(canonical({"schema":outcome["schema"],"status":"FAIL_FINAL_QUALIFICATION",
                    "error":{"type":type(error).__name__,"message":str(error)[:1024]},
                    "retainedCandidateNotQualified":True,"qualified":False}))
                sys.stdout.buffer.flush()
        else:
            sys.stdout.buffer.write(canonical({"schema":outcome["schema"],"status":"FAIL_BEFORE_OWNED_OUTPUT",
                "error":outcome.get("error"),"qualified":False}))
            sys.stdout.buffer.flush()
    return exit_code

if __name__ == "__main__":
    sys.exit(main())
