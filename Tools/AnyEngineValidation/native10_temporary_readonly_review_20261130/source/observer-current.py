#!/usr/bin/env python3
"""Fixed Native10 temporary metadata and current process-reference observation.
Read-only evidence only. No archive, removal, cache payload read, process signal,
compiler, test or future borrower/deletion authority is produced.
"""
import sys
sys.dont_write_bytecode = True
import os, stat, json, hashlib, time, signal, resource, base64, zlib, struct, errno

BUILD = "/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127"
TARGET = BUILD + "/temporary"
CACHE = BUILD + "/cache-upper"
SHARED = "/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
EXPECTED = {BUILD: ["2064","185098","17856","0","1002"],
            TARGET: ["2064","185100","17856","0","1002"],
            CACHE: ["2064","185102","16832","0","0"],
            SHARED: ["2064","168240","16832","0","0"]}
ORIGINALS = {
 "failureQualification": "0972d49fbcd863040866bc52fddb80ca937ef594",
 "failedJob": "8aab1ef21d360d9264c0fa6aa3d4545ee7325fdc",
 "failedGroupResult": "e672848d46d3b5740ed5ee097ef27f2db5925090",
 "ready": "5022f5b185892a266c6bb8c9fd634af9045dd000",
 "historicalInventory": "c91d295124e128bc7304c5fddac173ba10f56944",
 "originalController": "1db9ee187432d8be3a52b0abe3736dd864af44c1",
 "cacheCopyGuard": "b3d816109a8fa756146eab91c021591069416af6"}
START = time.monotonic()
HANDLES = [None]*32
SCANNER = [None, None, False]
FD_FAILED = False
CLOSE_ERRORS = []
STOP = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
LIMITS = []
GUARDS = 0
PROC_BYTES = 0
PROC_REQUESTED = 0
PROC_READS = 0
SEEN_FDS = 0
THREADS = 0
ERROR = None
OLD_HANDLER = None
TIMER_INSTALLED = False
RESTORE_ERRORS = []
PASS1 = None
PASS2 = None
PROTECTED1 = None
PROTECTED2 = None
BORROWERS = None
BEFORE_CAPACITY = None
AFTER_CAPACITY = None
DIR_FLAGS = os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
PATH_FLAGS = os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC
FILE_FLAGS = os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK
def need(ok, message):
    if not ok: raise RuntimeError("Native10 temporary observation: "+message)
def check_time():
    global GUARDS
    GUARDS += 1
    need(GUARDS <= 2000000 and time.monotonic()-START < 30,
         "prospective two-million guard / thirty-second bound")
def wall_only():
    need(time.monotonic()-START < 30, "thirty-second finalization bound")
def alarm(_sig, _frame):
    raise TimeoutError("Native10 temporary observation30s")
def call(function, *args, **kwargs):
    check_time()
    return function(*args, **kwargs)
def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True,
                      allow_nan=False).encode("ascii")
def hash_bytes(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()}

def meta(s):
 return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]

def acquire(path, flags, dir_fd=None):
    check_time()
    need(not FD_FAILED, "sticky descriptor custody failure")
    index = next((i for i, row in enumerate(HANDLES) if row is None), None)
    need(index is not None, "fixed32 descriptor custody bound")
    row = [None, os.fsdecode(path), False]
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        HANDLES[index] = row
        try:
            fd = os.open(path, flags, dir_fd=dir_fd)
        except BaseException:
            HANDLES[index] = None
            raise
        row[0] = fd
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def release(fd):
    global FD_FAILED
    index = next((i for i, row in enumerate(HANDLES)
                  if row is not None and row[0] == fd), None)
    need(index is not None and not HANDLES[index][2],
         "one owned close; never retry a retained uncertain descriptor")
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        row = HANDLES[index]
        row[2] = True
        try:
            os.close(fd)
            HANDLES[index] = None
        except BaseException as error:
            FD_FAILED = True
            CLOSE_ERRORS.append({"fd": fd, "path": row[1],
                                 "error": type(error).__name__ + ": " + str(error)[:200]})
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)


def close_scanner():
    global FD_FAILED
    if SCANNER[0] is None: return
    need(not SCANNER[2], "never retry an uncertain directory iterator close")
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        SCANNER[2] = True
        try:
            SCANNER[0].close()
            SCANNER[0] = None
            SCANNER[1] = None
            SCANNER[2] = False
        except BaseException as error:
            FD_FAILED = True
            CLOSE_ERRORS.append({"iterator":SCANNER[1],
                                 "error":type(error).__name__+": "+str(error)[:200]})
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)

def scan(fd, label, maximum, consume):
    check_time()
    need(not FD_FAILED and SCANNER[0] is None and not SCANNER[2],
         "one positively closed iterator at a time")
    call(os.lseek, fd, 0, os.SEEK_SET)
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        SCANNER[1] = label
        try: SCANNER[0] = os.scandir(fd)
        except BaseException:
            SCANNER[1] = None
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    count = 0
    try:
        while True:
            check_time()
            try: entry = next(SCANNER[0])
            except StopIteration: break
            need(count < maximum, "incremental directory-entry bound")
            name = entry.name
            need(type(name) is str and name not in ("", ".", "..") and
                 "/" not in name and "\0" not in name and len(os.fsencode(name)) <= 255,
                 "one finite physical child name")
            count += 1
            consume(name)
    finally:
        if SCANNER[0] is not None and not SCANNER[2]: close_scanner()
    return count

def names(fd, label, maximum):
    value = []
    scan(fd, label, maximum, value.append)
    need(len(value) == len(set(value)), "unique complete directory names")
    return sorted(value)

def close_since(prior):
    for row in reversed(HANDLES):
        if row is not None and id(row) not in prior and row[0] is not None and not row[2]:
            release(row[0])

def chain(path, readable=False):
    need(type(path) is str and path.startswith("/") and
         path == os.path.normpath(path) and "//" not in path and
         all(x not in ("", ".", "..") for x in path.split("/")[1:]),
         "fixed canonical physical path")
    fd = acquire("/", PATH_FLAGS|os.O_DIRECTORY)
    initial = meta(call(os.fstat, fd))
    need(stat.S_ISDIR(int(initial[2])) and
         initial == meta(call(os.stat, "/", follow_symlinks=False)), "physical root descriptor")
    rows = [(None, "/", fd, initial, "/")]
    built = ""
    parts = path.split("/")[1:]
    for index, name in enumerate(parts):
        before = meta(call(os.stat, name, dir_fd=fd, follow_symlinks=False))
        need(stat.S_ISDIR(int(before[2])), "physical no-symlink ancestor")
        flags = DIR_FLAGS if readable and index == len(parts)-1 else PATH_FLAGS|os.O_DIRECTORY
        child = acquire(name, flags, dir_fd=fd)
        need(meta(call(os.fstat, child)) == before ==
             meta(call(os.stat, name, dir_fd=fd, follow_symlinks=False)),
             "ancestor before/open/named full11")
        built += "/"+name
        if built in EXPECTED:
            need(before[:5] == EXPECTED[built], "exact original owned directory first5")
        rows.append((fd, name, child, before, built))
        fd = child
    return fd, rows

def check_chain(rows, leaf_full=True):
    result = []
    for index, (parent, name, fd, before, path) in enumerate(rows):
        current = meta(call(os.fstat, fd))
        named = meta(call(os.stat, "/", follow_symlinks=False)) if parent is None else \
                meta(call(os.stat, name, dir_fd=parent, follow_symlinks=False))
        need(current == named and current[:5] == before[:5], "physical current ancestor name/FD/first5")
        if index == len(rows)-1 and leaf_full:
            need(current == before, "complete current leaf directory full11 unchanged")
        result.append({"path":path, "before":before, "after":current,
                       "full11Unchanged":current == before})
    return result

def protected():
    result = []
    for path in (BUILD, CACHE, SHARED):
        prior = {id(row) for row in HANDLES if row is not None}
        try:
            fd, anchors = chain(path)
            before = meta(call(os.fstat, fd))
            lineage = check_chain(anchors)
            result.append({"path":path, "metadata11":before, "lineage":lineage,
                           "payloadBytesRead":0, "childrenEnumerated":0})
        finally: close_since(prior)
    return result

def inventory():
    prior = {id(row) for row in HANDLES if row is not None}
    rows = {}
    physical = set()
    totals = {"entries":0,"files":0,"directories":0,"logicalBytes":0,
              "allocatedBytes":0,"chargedBytes":0}
    try:
        root, anchors = chain(TARGET, True)
        def visit(fd, relative, initial, depth):
            check_time()
            need(depth <= 16 and len(rows) < 2048 and relative not in rows,
                 "finite complete temporary-only membership")
            current = meta(call(os.fstat, fd))
            need(current == initial and current[0] == "2064" and current[3] == "0" and
                 current[4] in ("0","1002"), "same device/original Root-owned temporary member")
            identity = (current[0], current[1])
            need(identity not in physical, "no repeated inode or hardlink alias")
            physical.add(identity)
            directory = stat.S_ISDIR(int(current[2]))
            need(directory or (stat.S_ISREG(int(current[2])) and current[5] == "1"),
                 "only directories or single-link regular files")
            need(0 <= int(current[6]) <= 268435456 and int(current[7]) >= 0,
                 "bounded metadata-only entry size")
            row = {"relativePath":relative,"kind":"directory" if directory else "file",
                   "metadata11":current}
            rows[relative] = row
            totals["entries"] += 1
            totals["directories" if directory else "files"] += 1
            totals["logicalBytes"] += int(current[6])
            totals["allocatedBytes"] += int(current[7])*512
            totals["chargedBytes"] += max(int(current[6]), int(current[7])*512)
            need(totals["chargedBytes"] <= 838860800, "finite original800MiB metadata accounting ceiling")
            if directory:
                children = names(fd, TARGET+("/"+relative if relative else ""), 2048)
                row["names"] = children
                for name in children:
                    child_relative = relative+"/"+name if relative else name
                    need(len(os.fsencode(child_relative)) <= 4096, "finite complete relative path")
                    before = meta(call(os.stat, name, dir_fd=fd, follow_symlinks=False))
                    need(stat.S_ISDIR(int(before[2])) or stat.S_ISREG(int(before[2])),
                         "no symbolic link, device, socket or other special entry")
                    child = acquire(name, DIR_FLAGS if stat.S_ISDIR(int(before[2])) else PATH_FLAGS, dir_fd=fd)
                    try:
                        visit(child, child_relative, before, depth+1)
                        need(meta(call(os.stat, name, dir_fd=fd, follow_symlinks=False)) == before,
                             "same complete named member after observation")
                    finally:
                        if any(x is not None and x[0] == child and not x[2] for x in HANDLES):
                            release(child)
                need(names(fd, TARGET+("/"+relative if relative else ""), 2048) == children,
                     "complete child-name set unchanged after descendants")
            need(meta(call(os.fstat, fd)) == initial, "all current member full11 fields unchanged")
        visit(root, "", meta(call(os.fstat, root)), 0)
        lineage = check_chain(anchors)
        raw = canonical(rows)
        need(len(raw) <= 1572864, "bounded whole temporary member manifest")
        return {"root":TARGET, "rootOwner":EXPECTED[TARGET], "rows":rows,
                "manifestPin":hash_bytes(raw), "totals":totals, "lineage":lineage,
                "payloadBytesRead":0, "symlinksFollowed":0}
    finally: close_since(prior)


def proc_read(parent, name, maximum):
    global PROC_BYTES, PROC_REQUESTED, PROC_READS
    need(name in ("stat","maps","mountinfo"), "closed synthetic proc read names")
    fd = acquire(name, FILE_FLAGS, dir_fd=parent)
    try:
        before = meta(call(os.fstat, fd))
        need(stat.S_ISREG(int(before[2])), "ordinary proc metadata stream")
        data = bytearray()
        while True:
            count = min(65536, maximum+1-len(data))
            need(count > 0 and PROC_READS < 32768 and
                 PROC_REQUESTED+count <= 33554432, "prospective32MiB proc-only read budget")
            PROC_READS += 1
            PROC_REQUESTED += count
            part = call(os.read, fd, count)
            PROC_BYTES += len(part)
            if not part: break
            need(len(data)+len(part) <= maximum, "bounded complete proc metadata stream")
            data.extend(part)
        need(meta(call(os.fstat, fd))[:5] == before[:5],
             "same synthetic proc file identity across read")
        return bytes(data)
    finally:
        if any(x is not None and x[0] == fd and not x[2] for x in HANDLES): release(fd)

def proc_stat(parent, wanted):
    raw = proc_read(parent, "stat", 8192)
    closing = raw.rfind(b")")
    need(0 < closing < len(raw)-2 and raw.startswith(str(wanted).encode("ascii")+b" ("),
         "exact proc PID/TID identity")
    fields = raw[closing+2:].split()
    need(len(fields) >= 22 and len(fields[0]) == 1 and
         all(fields[index].isdigit() for index in (1,2,3,19)), "complete finite proc ownership fields")
    return {"id":wanted,"ppid":int(fields[1]),"pgid":int(fields[2]),"sid":int(fields[3]),
            "startTicks":fields[19].decode("ascii")}

def proc_numbers(fd, label, maximum):
    values = names(fd, label, maximum)
    output = [int(x) for x in values if x.isascii() and x.isdecimal() and str(int(x)) == x]
    need(all(0 <= x <= 2147483647 for x in output), "finite canonical proc identifiers")
    return sorted(output)

def under_target(path):
    return path == TARGET or path.startswith(TARGET+"/")

def proc_reference(parent, name, pid, tid, kind, target_inodes, records, optional=True):
    check_time()
    try:
        before = call(os.readlink, name, dir_fd=parent)
        observed = call(os.stat, name, dir_fd=parent, follow_symlinks=True)
        after = call(os.readlink, name, dir_fd=parent)
    except FileNotFoundError:
        if optional: return False
        raise
    need(before == after and len(os.fsencode(before)) <= 8192, "stable bounded synthetic reference")
    identity = (str(observed.st_dev),str(observed.st_ino))
    matched_inode = identity in target_inodes
    matched_path = under_target(before)
    if matched_inode or matched_path:
        need(len(records) < 1024, "bounded matching borrower report")
        records.append({"pid":pid,"tid":tid,"kind":kind,"reference":name,"target":before,
                        "device":identity[0],"inode":identity[1],
                        "memberInodeMatch":matched_inode,"temporaryPathMatch":matched_path})
    return True

def maps_references(raw, pid, target_inodes, records):
    need(len(raw.splitlines()) <= 32768, "finite complete mapped-file rows")
    for line in raw.splitlines():
        check_time()
        parts = line.split(None,5)
        need(len(parts) >= 5 and len(parts[0].split(b"-")) == 2 and
             len(parts[3].split(b":")) == 2 and parts[4].isdigit(), "complete maps identity fields")
        major,minor = parts[3].split(b":")
        need(0 < len(major) <= 8 and 0 < len(minor) <= 8 and
             all(c in b"0123456789abcdefABCDEF" for c in major+minor), "finite maps device")
        identity = (str(os.makedev(int(major,16),int(minor,16))),str(int(parts[4])))
        pathname = parts[5].decode("utf-8","surrogateescape") if len(parts) == 6 else ""
        if identity in target_inodes or under_target(pathname):
            need(len(records) < 1024, "bounded matching mapped-file report")
            records.append({"pid":pid,"tid":None,"kind":"mapping","device":identity[0],
                            "inode":identity[1],"target":pathname,
                            "memberInodeMatch":identity in target_inodes,
                            "temporaryPathMatch":under_target(pathname)})

def mount_text(value):
    result = ""
    index = 0
    while index < len(value):
        if value[index] == "\\":
            token = value[index:index+4]
            need(token in ("\\040","\\011","\\012","\\134"), "closed mountinfo path escapes")
            result += chr(int(token[1:],8))
            index += 4
        else:
            result += value[index]
            index += 1
    need(result.startswith("/") and "\0" not in result, "absolute synthetic mount path")
    return result

def mount_rows(raw):
    text = raw.decode("utf-8","surrogateescape")
    lines = text.splitlines()
    need(0 < len(lines) <= 4096 and text.endswith("\n"), "complete finite mountinfo")
    result = []
    identifiers = set()
    for line in lines:
        check_time()
        fields = line.split(" ")
        need(len(fields) >= 10 and "-" in fields and fields.index("-") >= 6,
             "complete mountinfo field layout")
        separator = fields.index("-")
        need(len(fields) == separator+4 and fields[0].isascii() and fields[0].isdecimal() and
             fields[1].isascii() and fields[1].isdecimal(), "finite mount identifiers")
        identifier = int(fields[0])
        need(identifier > 0 and identifier not in identifiers, "unique positive mount ID")
        identifiers.add(identifier)
        device_parts = fields[2].split(":")
        need(len(device_parts) == 2 and all(x.isascii() and x.isdecimal() for x in device_parts),
             "canonical mount device")
        device = str(os.makedev(int(device_parts[0]),int(device_parts[1])))
        result.append({"id":identifier,"parent":int(fields[1]),"device":device,
                       "root":mount_text(fields[3]),"mountPoint":mount_text(fields[4]),
                       "raw":line})
    return result

def process_references(member_rows):
    global SEEN_FDS, THREADS
    need(all(row is None for row in HANDLES) and SCANNER[0] is None,
         "no target descriptors retained into independent process census")
    target_inodes = {(row["metadata11"][0],row["metadata11"][1]) for row in member_rows.values()}
    prior = set()
    observed = []
    matches = []
    errors = []
    changed = []
    namespace_rows = {}
    def changed_row(value):
        need(len(changed) < 1024, "bounded process churn record before append")
        changed.append(value)
    start_pids = []
    end_pids = []
    proc_pin = None
    physical_target = None
    try:
        proc = acquire("/proc", DIR_FLAGS)
        proc_pin = meta(call(os.fstat,proc))
        own = acquire(str(os.getpid()), DIR_FLAGS, dir_fd=proc)
        try: self_mount_raw = proc_read(own,"mountinfo",1048576)
        finally: release(own)
        self_mounts = mount_rows(self_mount_raw)
        containing = [row for row in self_mounts if TARGET == row["mountPoint"] or
                      TARGET.startswith(row["mountPoint"].rstrip("/")+"/")]
        need(containing, "current mount covering exact temporary path")
        covering = max(containing,key=lambda row:len(row["mountPoint"]))
        need(covering["device"] == EXPECTED[TARGET][0], "exact temporary filesystem device")
        suffix = TARGET[len(covering["mountPoint"].rstrip("/")):]
        physical_target = os.path.normpath(covering["root"].rstrip("/")+suffix)
        for row in self_mounts:
            if under_target(row["mountPoint"]):
                matches.append({"pid":os.getpid(),"tid":None,"kind":"mount-at-target",
                                "mount":row})
        start_pids = proc_numbers(proc,"/proc",8192)
        need(0 < len(start_pids) <= 4096, "bounded initial process census")
        for pid in start_pids:
            check_time()
            before_handles = {id(row) for row in HANDLES if row is not None}
            try:
                parent = acquire(str(pid),DIR_FLAGS,dir_fd=proc)
                first = proc_stat(parent,pid)
                maps_raw = proc_read(parent,"maps",2097152)
                maps_references(maps_raw,pid,target_inodes,matches)
                task = acquire("task",DIR_FLAGS,dir_fd=parent)
                tids = proc_numbers(task,"/proc/"+str(pid)+"/task",8192)
                need(tids and THREADS+len(tids) <= 8192, "bounded whole thread census")
                THREADS += len(tids)
                for tid in tids:
                    thread_handles = {id(row) for row in HANDLES if row is not None}
                    try:
                        thread = acquire(str(tid),DIR_FLAGS,dir_fd=task)
                        first_thread = proc_stat(thread,tid)
                        for name in ("cwd","root","exe"):
                            if not proc_reference(thread,name,pid,tid,name,target_inodes,matches):
                                changed_row({"pid":pid,"tid":tid,"kind":"missing-process-reference",
                                             "reference":name})
                        fds = acquire("fd",DIR_FLAGS,dir_fd=thread)
                        fd_sets = []
                        for iteration in range(2):
                            current_fds = []
                            def one_fd(name):
                                global SEEN_FDS
                                need(name.isascii() and name.isdecimal() and str(int(name)) == name,
                                     "canonical synthetic fd name")
                                need(SEEN_FDS < 131072, "global finite fd-reference visits")
                                SEEN_FDS += 1
                                current_fds.append(int(name))
                                if not proc_reference(fds,name,pid,tid,"fd",target_inodes,matches):
                                    changed_row({"pid":pid,"tid":tid,"kind":"fd-closed-during-observation",
                                                    "fd":int(name)})
                            scan(fds,"/proc/"+str(pid)+"/task/"+str(tid)+"/fd",65536,one_fd)
                            fd_sets.append(sorted(current_fds))
                        if fd_sets[0] != fd_sets[1]:
                            changed_row({"pid":pid,"tid":tid,"kind":"fd-membership-changed"})
                        release(fds)
                        ns = acquire("ns",DIR_FLAGS,dir_fd=thread)
                        namespace = call(os.readlink,"mnt",dir_fd=ns)
                        need(namespace.startswith("mnt:[") and namespace.endswith("]") and
                             namespace[5:-1].isascii() and namespace[5:-1].isdecimal(),
                             "actual current mount namespace identity")
                        if namespace not in namespace_rows:
                            need(len(namespace_rows) < 256, "finite unique mount namespaces")
                            raw = proc_read(thread,"mountinfo",1048576)
                            mounts = mount_rows(raw)
                            selected = [row for row in mounts
                                        if under_target(row["mountPoint"]) or
                                        (row["device"] == EXPECTED[TARGET][0] and
                                         (row["root"] == physical_target or
                                          row["root"].startswith(physical_target+"/")))]
                            namespace_rows[namespace] = {"namespace":namespace,"pid":pid,"tid":tid,
                                                         "pin":hash_bytes(raw),"mountCount":len(mounts),
                                                         "matchingMounts":selected}
                            for row in selected:
                                need(len(matches) < 1024, "bounded matching mount report")
                                matches.append({"pid":pid,"tid":tid,"kind":"mount-reference",
                                                "namespace":namespace,"mount":row})
                        need(call(os.readlink,"mnt",dir_fd=ns) == namespace,
                             "same thread mount namespace after metadata stream")
                        release(ns)
                        if proc_stat(thread,tid) != first_thread:
                            changed_row({"pid":pid,"tid":tid,"kind":"thread-identity-changed"})
                    finally: close_since(thread_handles)
                final_tids = proc_numbers(task,"/proc/"+str(pid)+"/task",8192)
                if final_tids != tids:
                    changed_row({"pid":pid,"kind":"thread-membership-changed"})
                if proc_stat(parent,pid) != first:
                    changed_row({"pid":pid,"kind":"process-identity-changed"})
                observed.append({"pid":pid,"identity":first,"threadIDs":tids,
                                 "mapsPin":hash_bytes(maps_raw)})
            except OSError as error:
                need(len(errors) < 64, "bounded process-observation error list")
                errors.append({"pid":pid,"type":type(error).__name__,"errno":error.errno,
                               "message":str(error)[:160]})
            finally: close_since(before_handles)
            need(len(changed) <= 1024, "bounded process churn record")
        end_pids = proc_numbers(proc,"/proc",8192)
        if start_pids != end_pids:
            changed_row({"kind":"global-process-membership-changed",
                            "added":sorted(set(end_pids)-set(start_pids)),
                            "removed":sorted(set(start_pids)-set(end_pids))})
        need(meta(call(os.fstat,proc))[:5] == proc_pin[:5], "same actual proc filesystem root")
        return {"initialPIDs":start_pids,"finalPIDs":end_pids,"processes":observed,
                "threads":THREADS,"fdReferenceVisits":SEEN_FDS,"matches":matches,"errors":errors,
                "changes":changed,"mountNamespaces":namespace_rows,
                "selfMountInfoPin":hash_bytes(self_mount_raw),"physicalTargetRoot":physical_target,
                "processProbeComplete":not errors and len(observed) == len(start_pids),
                "stableObservedMembership":not changed,
                "noBorrowersObserved":not matches and not errors and not changed,
                "nonAtomicObservationOnly":True,"futureAbsenceClaim":False,
                "historicalNumericPGID":2328932,
                "currentProcessesWithHistoricalNumericPGID":[row["pid"] for row in observed
                                                           if row["identity"]["pgid"] == 2328932],
                "sameNumericPGIDDoesNotEstablishHistoricalIdentity":True,
                "processesSignalled":0,"processCommandLinesOrEnvironmentsRead":False}
    finally: close_since(prior)

def capacity():
    result = {}
    for path in ("/","/mnt/development"):
        value = call(os.statvfs,path)
        result[path] = {"availableBytes":value.f_bavail*value.f_frsize,
                        "fragmentBytes":value.f_frsize}
    return result


exit_code = 1
try:
    need(sys.flags.isolated == 1 and sys.flags.dont_write_bytecode == 1 and
         sys.flags.optimize == 0 and len(sys.argv) == 1 and
         os.uname().nodename == "torah-social" and os.uname().machine == "aarch64" and
         os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0,
         "one isolated unoptimized Root Oracle source invocation")
    for name, kind, soft_cap, hard_cap in (
        ("AS",resource.RLIMIT_AS,268435456,268435456),
        ("CPU",resource.RLIMIT_CPU,20,25),
        ("NOFILE",resource.RLIMIT_NOFILE,32,32),
        ("FSIZE",resource.RLIMIT_FSIZE,0,0),
        ("CORE",resource.RLIMIT_CORE,0,0)):
        before = resource.getrlimit(kind)
        hard = hard_cap if before[1] == resource.RLIM_INFINITY else min(before[1],hard_cap)
        soft = min(soft_cap if before[0] == resource.RLIM_INFINITY else min(before[0],soft_cap),hard)
        resource.setrlimit(kind,(soft,hard))
        actual = resource.getrlimit(kind)
        need(actual == (soft,hard), "exact inherited nonraising resource limits")
        LIMITS.append({"name":name,"before":list(before),"applied":list(actual)})
    OLD_HANDLER = signal.getsignal(signal.SIGALRM)
    need(signal.getitimer(signal.ITIMER_REAL) == (0.0,0.0), "no borrowed alarm replacement")
    signal.signal(signal.SIGALRM,alarm)
    TIMER_INSTALLED = True
    signal.setitimer(signal.ITIMER_REAL,max(.000001,30-(time.monotonic()-START)))
    BEFORE_CAPACITY = capacity()
    PROTECTED1 = protected()
    PASS1 = inventory()
    BORROWERS = process_references(PASS1["rows"])
    PASS2 = inventory()
    PROTECTED2 = protected()
    AFTER_CAPACITY = capacity()
    need(PASS1["rows"] == PASS2["rows"] and PASS1["manifestPin"] == PASS2["manifestPin"] and
         PASS1["totals"] == PASS2["totals"], "two complete exact current temporary manifests")
    need([(x["path"],x["metadata11"]) for x in PROTECTED1] ==
         [(x["path"],x["metadata11"]) for x in PROTECTED2],
         "protected build/cache/shared root full11 unchanged without child or payload reads")
    need(not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES) and
         SCANNER[0] is None and not SCANNER[2], "positive complete owned observation custody closure")
    check_time()
    exit_code = 0
except BaseException as exc:
    ERROR = {"type":type(exc).__name__,"message":str(exc)[:800]}
finally:
    previous = signal.pthread_sigmask(signal.SIG_BLOCK,STOP)
    try:
        if SCANNER[0] is not None and not SCANNER[2]:
            try: close_scanner()
            except BaseException: pass
        for row in reversed(HANDLES):
            if row is not None and row[0] is not None and not row[2]:
                try: release(row[0])
                except BaseException: pass
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

closed = not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES) and \
         SCANNER[0] is None and not SCANNER[2]
if not closed: exit_code = 1
payload = {
 "schema":"pinkha-native10-temporary-readonly-review-v1",
 "status":"OBSERVED_COMPLETE_REVIEW_ONLY" if exit_code == 0 else "FAIL_REVIEW_RETAINED",
 "target":TARGET,"build":BUILD,"protected":[CACHE,SHARED],"originalEvidencePins":ORIGINALS,
 "historicalChargedBytes":386769768,"historicalChargedBytesAreNotCurrentOrReclaimed":True,
 "manifest":None if PASS1 is None else PASS1,
 "secondManifest":None if PASS2 is None else {"pin":PASS2["manifestPin"],"totals":PASS2["totals"],
                                            "lineage":PASS2["lineage"]},
 "bothCompleteManifestsEqual":PASS1 is not None and PASS2 is not None and
                              PASS1["rows"] == PASS2["rows"],
 "protectedBefore":PROTECTED1,"protectedAfter":PROTECTED2,
 "processReferences":BORROWERS,"capacityBefore":BEFORE_CAPACITY,"capacityAfter":AFTER_CAPACITY,
 "limits":LIMITS,"guards":GUARDS,"procMetadataBytesRead":PROC_BYTES,
 "procRequestedBytes":PROC_REQUESTED,"procReadCalls":PROC_READS,
 "allOwnedDescriptorsAndIteratorsClosed":closed,"descriptorFailure":FD_FAILED,
 "uncertainOwnedDescriptors":[{"fd":x[0],"path":x[1],"uncertain":x[2]} for x in HANDLES if x is not None],
 "uncertainIterator":None if SCANNER[0] is None else {"path":SCANNER[1],"uncertain":SCANNER[2]},
 "cleanupErrors":CLOSE_ERRORS,"error":ERROR,
 "temporaryPayloadBytesRead":0,"protectedCachePayloadBytesRead":0,
 "protectedCacheChildrenEnumerated":0,"sourceOrEvidencePayloadsRead":0,
 "filesystemWrites":0,"filesDeleted":0,"directoriesDeleted":0,"children":0,
 "signalsSentToOtherProcesses":0,"compilers":0,"GoQueries":0,"testEvents":0,
 "recoveryOrDuplicateBytesEstablished":False,"disposalAuthorizedByThisObservation":False,
 "futureProcessAbsenceClaim":False,
 "requiredLaterDecision":"Root exact-subtree owner release after current members, recovery or derived-output proof, and a fresh bounded borrower/activity check. Preserve temporary root and both caches.",
 "seconds":time.monotonic()-START}
wire = None
try:
    wall_only()
    raw = canonical(payload)
    need(len(raw) <= 2097152, "bounded complete original review payload")
    compressor = zlib.compressobj(6,zlib.DEFLATED,-15)
    compressed = b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff" + \
        compressor.compress(raw)+compressor.flush()+struct.pack("<II",zlib.crc32(raw)&0xffffffff,len(raw))
    need(0 < len(compressed) <= 131072, "bounded complete deterministic gzip review frame")
    outer = {"schema":"pinkha-native10-temporary-readonly-review-frame-v1",
             "status":payload["status"],"body":base64.b64encode(compressed).decode("ascii"),
             "rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
             "gzipBytes":len(compressed),"gzipSHA256":hashlib.sha256(compressed).hexdigest(),
             "allOwnedDescriptorsAndIteratorsClosed":closed,"exitCode":exit_code,
             "seconds":time.monotonic()-START}
    wire = canonical(outer)+b"\n"
    need(len(wire) <= 196608, "bounded complete original stdout")
    wall_only()
except BaseException as exc:
    exit_code = 1
    wire = canonical({"schema":"pinkha-native10-temporary-readonly-review-frame-v1",
                      "status":"FAIL_BOUNDED_OUTPUT","error":{"type":type(exc).__name__,
                      "message":str(exc)[:800]},"originalError":ERROR,
                      "allOwnedDescriptorsAndIteratorsClosed":closed,"cleanupErrors":CLOSE_ERRORS,
                      "filesDeleted":0,"children":0})+b"\n"
try:
    sys.stdout.buffer.write(wire)
    sys.stdout.buffer.flush()
    wall_only()
finally:
    if TIMER_INSTALLED:
        try: signal.setitimer(signal.ITIMER_REAL,0)
        except BaseException as exc: RESTORE_ERRORS.append("cancel: "+type(exc).__name__)
        try: signal.signal(signal.SIGALRM,OLD_HANDLER)
        except BaseException as exc: RESTORE_ERRORS.append("restore: "+type(exc).__name__)
if RESTORE_ERRORS: raise RuntimeError("observation alarm restoration failure: "+repr(RESTORE_ERRORS))
raise SystemExit(exit_code)
