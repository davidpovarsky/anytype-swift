#!/usr/bin/env python3
"""One fixed origin-byte child, bounded pipes, same f9-owned process group.
Import is definitions only. The caller pins these bytes before loading them.
"""
import hashlib, json, os, resource, selectors, signal, stat, subprocess, sys, time

PREP = "/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1"
WRAPPER = PREP + "/plain_cache_origin_transition_pipe.py"
CALLER = PREP + "/qualify_plain_cache_origin_transition.py"
OUTPUT = "/mnt/development/projects/evidence/pinkha-w1-plain-cache-origin-v2-20261128-attempt2"
COMMAND = OUTPUT + "/command"
RUNNER = "/mnt/development/projects/worktrees/anytype-cutover-final-20261127/Tools/TorahNativeOperations/legacy_cutover/owned_swift_commands.py"
OBS = "/mnt/development/projects/evidence/pinkha-w1-native10-cache-atime-observation-20261128-attempt2"
CUSTODY = "/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json"
PINS = {
    "library": (PREP + "/plain_cache_origin_transition.py", 58310, "d708b3bfadaf7e301805dc909aab93e13d8cae6025f7f69f46c9bf6a04d68294"),
    "observation": (PREP + "/cache-atime-observation.json", 1898, "05ed6145a9ecbfd9d022fa8c063290aa64f38c395bcb749ad6e5c8c9c46faeb3"),
    "observerDirectoryTransition": (PREP + "/cache-observer-directory-transition.json", 516, "da1474ad8d79312b4b1a61600bfeccd65715751ab59db767cbcceb7a47483d70"),
    "metadataMap": (OBS + "/metadata-transitions.json", 286973, "1706c41d128a866ef58dd3a292091e83ac5d471f999a7508c19e6b524a3a4425"),
    "observer": (OBS + "/observer.py", 11367, "2babe434e291dedc8ae1a2d8e5582721067fe6805c4bfa206a26bd421017c390"),
    "custody": (CUSTODY, 4038483, "175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1"),
    "runner": (RUNNER, 9527, "f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56"),
}
STDOUT_CAP, STDERR_CAP, JSON_CAP = 32768, 8192, 32768
OUTPUT_CAP, DEVICE = 262144, 2064
FILE_FLAGS = os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
DIR_FLAGS = FILE_FLAGS | os.O_DIRECTORY
CHILD_LIMITS = {"addressSpaceBytes":268435456, "cpuSoftSeconds":40,
                "cpuHardSeconds":45, "fileWriteBytes":0, "coreBytes":0,
                "libraryWallSeconds":45}
STOP = {signal.SIGTERM, signal.SIGINT}
LOADER = "import os,sys,stat,hashlib\np,n,h=sys.argv[1:4]\nassert p in (\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/plain_cache_origin_transition.py\",\"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/plain_cache_origin_transition_pipe.py\")\nassert n.isdecimal() and str(int(n))==n and 0<int(n)<=65536 and len(h)==64 and all(c in \"0123456789abcdef\" for c in h)\nfd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)\ndef identity(s): return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)\ntry:\n s=os.fstat(fd); before=identity(s)\n assert stat.S_ISREG(s.st_mode) and s.st_uid==0 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size==int(n)\n parts=[]; count=0\n while count<=int(n):\n  b=os.read(fd,min(65536,int(n)+1-count))\n  if not b: break\n  parts.append(b); count+=len(b)\n raw=b\"\".join(parts)\n assert count==int(n) and hashlib.sha256(raw).hexdigest()==h and identity(os.fstat(fd))==before and identity(os.stat(p,follow_symlinks=False))==before\nfinally: os.close(fd)\nsys.argv=[p]+sys.argv[4:]\nscope={\"__name__\":\"__main__\",\"__file__\":p,\"__builtins__\":__builtins__}\nexec(compile(raw,p,\"exec\",dont_inherit=True),scope,scope)\n"

def need(ok, message):
    if not ok: raise RuntimeError(message)

def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)+"\n").encode("ascii")

def identity(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def strict_json(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            need(key not in value, "duplicate JSON member")
            value[key] = item
        return value
    def nonfinite(value): raise ValueError("nonfinite JSON")
    return json.loads(raw.decode("utf-8", "strict"), object_pairs_hook=pairs, parse_constant=nonfinite)

def physical_directory(path, tick=lambda:None):
    need(path.startswith("/") and path != "/" and all(p not in ("",".","..") for p in path[1:].split("/")), "physical fixed path")
    fd = os.open("/", DIR_FLAGS)
    try:
        for part in path[1:].split("/"):
            tick()
            nxt = os.open(part, DIR_FLAGS, dir_fd=fd)
            os.close(fd)
            fd = nxt
        return fd
    except BaseException:
        os.close(fd)
        raise

def read_file(path, maximum, tick=lambda:None, expected=None, private=True):
    parent_path, name = path.rsplit("/",1)
    parent = physical_directory(parent_path, tick)
    fd = None
    try:
        fd = os.open(name, FILE_FLAGS, dir_fd=parent)
        st = os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and
             not (stat.S_IMODE(st.st_mode) & 0o022) and 0 <= st.st_size <= maximum,
             "bounded single regular input")
        if private:
            need(st.st_dev == DEVICE and st.st_uid == 0 and stat.S_IMODE(st.st_mode) == 0o600,
                 "private fixed input")
        before = identity(st)
        chunks, count, digest = [], 0, hashlib.sha256()
        while count <= st.st_size:
            tick()
            data = os.read(fd, min(65536, st.st_size+1-count))
            if not data: break
            chunks.append(data); count += len(data); digest.update(data)
        record = {"path":path,"bytes":count,"sha256":digest.hexdigest(),"identity":before}
        need(count == st.st_size and identity(os.fstat(fd)) == before and
             identity(os.stat(name,dir_fd=parent,follow_symlinks=False)) == before,
             "whole stable input and pathname")
        if expected is not None:
            need((path,count,record["sha256"]) == tuple(expected), "exact input bytes/SHA")
        return b"".join(chunks), record
    finally:
        if fd is not None: os.close(fd)
        os.close(parent)

def check_records(records, tick=lambda:None):
    for record in records:
        tick()
        parent_path,name = record["path"].rsplit("/",1)
        parent = physical_directory(parent_path,tick)
        fd = None
        try:
            fd = os.open(name,FILE_FLAGS,dir_fd=parent)
            need(identity(os.fstat(fd)) == record["identity"] and
                 identity(os.stat(name,dir_fd=parent,follow_symlinks=False)) == record["identity"],
                 "all ten retained input fields remain exact")
        finally:
            if fd is not None: os.close(fd)
            os.close(parent)

def input_records(tick=lambda:None):
    records = {}
    for role,pin in PINS.items():
        _,records[role] = read_file(pin[0], pin[1], tick, pin, role != "runner")
    _,records["pipeSource"] = read_file(WRAPPER,65536,tick)
    _,records["callerSource"] = read_file(CALLER,65536,tick)
    python = os.path.realpath(sys.executable)
    need(os.path.isabs(python) and os.readlink("/proc/self/exe") == python, "actual current Python executable")
    _,records["python"] = read_file(python,33554432,tick,private=False)
    return records

def owned_directory(path):
    need(path in (OUTPUT,COMMAND), "closed output directory")
    fd = physical_directory(path)
    st = os.fstat(fd)
    try:
        need(st.st_dev == DEVICE and st.st_uid == st.st_gid == 0 and
             stat.S_IMODE(st.st_mode) == 0o700, "owned private output directory")
        return fd, identity(st)[:5]
    except BaseException:
        os.close(fd)
        raise

def retain(path, raw, cap, tick=lambda:None):
    allowed = {COMMAND+"/origin-stdout.json",COMMAND+"/origin-stderr.log",
               COMMAND+"/child-result.json",COMMAND+"/started.json",
               COMMAND+"/result.json",OUTPUT+"/result.json"}
    need(path in allowed and type(raw) is bytes and len(raw) <= cap, "closed bounded retention")
    directory,name = path.rsplit("/",1)
    parent,before = owned_directory(directory)
    fd = None
    try:
        fd = os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=parent)
        st = os.fstat(fd)
        need(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == 0 and
             stat.S_IMODE(st.st_mode) == 0o600 and st.st_dev == DEVICE, "exclusive private output")
        view = memoryview(raw)
        while view:
            tick()
            n = os.write(fd,view); need(n > 0,"write progress"); view = view[n:]
        os.fsync(fd); os.fsync(parent)
        need(identity(os.fstat(parent))[:5] == before and
             identity(os.stat(directory,follow_symlinks=False))[:5] == before,
             "retained output directory identity")
    finally:
        if fd is not None: os.close(fd)
        os.close(parent)
    got,record = read_file(path,cap,tick)
    need(got == raw,"whole exact output readback")
    return record

def proc_record(pid):
    with open("/proc/"+str(pid)+"/stat","rb") as stream: raw = stream.read(8193)
    need(len(raw) <= 8192 and b") " in raw,"bounded process identity")
    fields = raw[raw.rfind(b") ")+2:].split()
    need(len(fields) >= 20,"complete process identity")
    return {"pid":pid,"ppid":int(fields[1]),"pgid":int(fields[2]),
            "sid":int(fields[3]),"startTicks":int(fields[19])}

def child_setup():
    for sig in STOP: signal.signal(sig,signal.SIG_DFL)
    signal.pthread_sigmask(signal.SIG_UNBLOCK,STOP|{signal.SIGALRM})
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
    resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
    resource.setrlimit(resource.RLIMIT_CPU,(40,45))

def launch_argv(python,pin,tail):
    return [python,"-I","-B","-c",LOADER,pin[0],str(pin[1]),pin[2],*tail]

def child_argv(python):
    return launch_argv(python,PINS["library"],[
            "--observation-bytes","1898","--observation-sha256",PINS["observation"][2],
            "--metadata-map-bytes","286973","--metadata-map-sha256",PINS["metadataMap"][2],
            "--observer-directory-transition-bytes","516",
            "--observer-directory-transition-sha256",PINS["observerDirectoryTransition"][2]])

def pipe_main():
    began = time.monotonic()
    deadline = began+48
    process = None
    selector = selectors.DefaultSelector()
    captured = {"stdout":bytearray(),"stderr":bytearray()}
    observed = {"stdout":0,"stderr":0}
    eof = {"stdout":False,"stderr":False}
    row = {"schema":"pinkha-fixed-origin-pipe-v1","status":"FAIL","signals":[],
           "childReaped":False,"childExitCode":None,"cleanupErrors":[],
           "limits":dict(CHILD_LIMITS),"stdoutCap":STDOUT_CAP,"stderrCap":STDERR_CAP,
           "loaderSHA256":hashlib.sha256(LOADER.encode("utf-8")).hexdigest()}
    pins = None
    rc = 1
    def tick():
        if time.monotonic() >= deadline: raise TimeoutError("bounded origin pipe deadline")
    def interrupted(number,_frame): raise RuntimeError("origin pipe interrupted "+str(number))
    def exited():
        return os.waitid(os.P_PID,process.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
    def reap():
        pid,status,usage = os.wait4(process.pid,0)
        need(pid == process.pid,"reaped exact owned child")
        process.returncode = os.waitstatus_to_exitcode(status)
        row.update(childReaped=True,childExitCode=process.returncode,
            childUsage={"userSeconds":usage.ru_utime,"systemSeconds":usage.ru_stime,
              "maximumRSSBytes":usage.ru_maxrss*1024,"minorFaults":usage.ru_minflt,
              "majorFaults":usage.ru_majflt,"inputBlocks":usage.ru_inblock,
              "outputBlocks":usage.ru_oublock,"voluntarySwitches":usage.ru_nvcsw,
              "involuntarySwitches":usage.ru_nivcsw})
    try:
        os.umask(0o077)
        need(os.path.abspath(__file__) == WRAPPER and sys.argv[1:] == ["--capture-once"] and
             sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize and
             os.geteuid() == 0,"fixed isolated pipe entry")
        need(os.getpid() == os.getpgrp() == os.getsid(0),"f9-owned leader/session")
        fd,_ = owned_directory(COMMAND); os.close(fd)
        for sig in STOP|{signal.SIGALRM}: signal.signal(sig,interrupted)
        signal.setitimer(signal.ITIMER_REAL,48)
        pins = input_records(tick)
        row["inputs"] = pins
        row["wrapper"] = proc_record(os.getpid())
        argv = child_argv(pins["python"]["path"])
        row["argv"] = argv
        oldmask = signal.pthread_sigmask(signal.SIG_BLOCK,STOP|{signal.SIGALRM})
        try:
            process = subprocess.Popen(argv,cwd=OUTPUT,env={"PATH":"/usr/bin:/bin","LC_ALL":"C.UTF-8"},
                stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,
                close_fds=True,start_new_session=False,preexec_fn=child_setup)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,oldmask)
        row["child"] = proc_record(process.pid)
        need(row["child"]["ppid"] == os.getpid() and
             row["child"]["pgid"] == row["child"]["sid"] == os.getpid(),"same owned group child")
        for name,stream in (("stdout",process.stdout),("stderr",process.stderr)):
            os.set_blocking(stream.fileno(),False)
            selector.register(stream,selectors.EVENT_READ,name)
        while not all(eof.values()) or exited() is None:
            tick()
            for key,_ in selector.select(.05):
                name = key.data
                data = os.read(key.fd,4096)
                if not data:
                    eof[name] = True; selector.unregister(key.fileobj); key.fileobj.close(); continue
                observed[name] += len(data)
                cap = STDOUT_CAP if name == "stdout" else STDERR_CAP
                remaining = cap-len(captured[name])
                captured[name].extend(data[:remaining])
                need(observed[name] <= cap,"origin "+name+" pipe cap")
        reap()
        need(row["childExitCode"] == 0 and not captured["stderr"],"normal quiet origin child")
        value = strict_json(bytes(captured["stdout"]))
        need(value.get("schema") == "pinkha-new-plain-go-cache-origin-admission-v3" and
             value.get("status") == "PASS_READONLY_PLAIN_COPY_BYTE_AND_EXACT_METADATA_ADMISSION_V3",
             "successful exact origin receipt")
        check_records(pins.values(),tick)
        row["status"] = "PASS_PIPE_CHILD_NORMAL_NOT_OUTER_ACCEPTANCE"
        rc = 0
    except BaseException as error:
        row["error"] = {"type":type(error).__name__,"message":str(error)[:2048]}
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        for sig in STOP: signal.signal(sig,signal.SIG_IGN)
        if process is not None and not row["childReaped"]:
            try:
                for number in (signal.SIGTERM,signal.SIGKILL):
                    if exited() is not None: break
                    os.kill(process.pid,number); row["signals"].append(int(number))
                    until = time.monotonic()+2
                    while exited() is None and time.monotonic() < until: time.sleep(.02)
                if exited() is None: raise RuntimeError("child remains unreaped; outer f9 owns group cleanup")
                reap()
            except BaseException as error:
                row["cleanupErrors"].append({"type":type(error).__name__,"message":str(error)[:1024]})
        for stream in (() if process is None else (process.stdout,process.stderr)):
            if stream is not None: stream.close()
        selector.close()
        if row["signals"] or row["cleanupErrors"] or not row["childReaped"]: rc = 1
        row["status"] = row["status"] if rc == 0 else "FAIL"
        row["seconds"] = time.monotonic()-began
        row["pipeBytesObserved"] = observed
        row["pipeEOF"] = eof
        row["stdoutComplete"] = eof["stdout"] and observed["stdout"] == len(captured["stdout"])
        row["stderrComplete"] = eof["stderr"] and observed["stderr"] == len(captured["stderr"])
        try:
            row["stdout"] = retain(COMMAND+"/origin-stdout.json",bytes(captured["stdout"]),STDOUT_CAP)
            row["stderr"] = retain(COMMAND+"/origin-stderr.log",bytes(captured["stderr"]),STDERR_CAP)
            body = canonical(row)
            need(len(body) <= JSON_CAP,"bounded pipe child record")
            retained = retain(COMMAND+"/child-result.json",body,JSON_CAP)
            sys.stdout.buffer.write(canonical({"status":row["status"],"childResult":retained}))
            sys.stdout.buffer.flush()
        except BaseException as error:
            rc = 1
            sys.stdout.buffer.write(canonical({"status":"FAIL_RETENTION",
                "error":{"type":type(error).__name__,"message":str(error)[:1024]}}))
            sys.stdout.buffer.flush()
    return rc

if __name__ == "__main__":
    sys.exit(pipe_main())
