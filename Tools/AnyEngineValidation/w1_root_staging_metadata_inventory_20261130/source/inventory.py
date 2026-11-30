#!/usr/bin/env python3
"""Bounded W1 /var/lib directory metadata inventory, for review only.
No file payload, process census, mount parser, child, write, or disposal action.
Run once by the owner as /usr/bin/python3 -I -B -c <this exact source>.
"""
import sys
sys.dont_write_bytecode = True
import os, stat, json, hashlib, time, signal, resource, base64, zlib, struct

BASE = "/var/lib"
PREFIXES = ("pinkha-c-", "pinkha-e-", "pinkha-w1-")
PROTECTED_ROOTS = {
 "/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1":"current SDK838 source and metadata",
 "/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1":"current ANY904 and native1742 source and metadata",
 "/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8":"current GNU8 controls",
 "/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt8":"current GNU8 output namespace",
 "/var/lib/pinkha-c-journal68-sdk838-inputs-20261130-capture1":"current Journal838 capture namespace",
 "/var/lib/pinkha-w1-cloud-filesv2-20261127":"protected FilesV2 accounts, configuration and evidence",
 "/var/lib/pinkha-heart-current-storage17-source-20261129-1":"protected Heart17 source custody",
 "/var/lib/pinkha-root-native-source-controls-20261129-1":"protected current native source controls",
 "/var/lib/pinkha-native-current-heart-source-carrier-20261129-1":"protected current Heart source carrier",
 "/var/lib/pinkha-w3-snapshot-owner-source-custody-20261129-1":"protected current snapshot-owner source custody"}
PROTECTED_MARKERS = ("heart","filesv2","files-v2","files_v2","account","store","storage",
                     "sdk838","native56-current1742")
MAX_BASE_NAMES = 8192
MAX_ROOTS = 256
MAX_ENTRIES = 100000
MAX_DEPTH = 16
MAX_PATH_BYTES = 4096
MAX_METADATA_STREAM = 67108864
MAX_SKIP_SAMPLES = 32
START = time.monotonic()
HANDLES = [None]*32
SCANNER = [None, None, False]
FD_FAILED = False
CLOSE_ERRORS = []
STOP = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
DIR_FLAGS = os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
GUARDS = 0
ENTRIES = 0
METADATA_STREAM_BYTES = 0
LIMITS = []
ROOT_RESULTS = []
ROOT_STATES = []
SKIP_SAMPLES = []
SKIP_SAMPLE_OMITTED = 0
GLOBAL_PHYSICAL = {}
DIRECTORY_IDENTITIES = set()
ROOT_DEVICE = None
BASE_NAMES = None
BASE_AFTER_NAMES_PIN = None
BASE_ENUMERATION = None
ANCHOR_REPORT = []
CAPACITY_BEFORE = None
CAPACITY_AFTER = None
COMPLETE = False
ERROR = None
CURRENT_PATH = None
def need(ok, message):
    if not ok: raise RuntimeError("W1 ROOT metadata inventory: "+message)
def check_time():
    global GUARDS
    GUARDS += 1
    need(GUARDS <= 2000000 and time.monotonic()-START < 25,
         "prospective two-million guard / twenty-five-second work bound")
def wall_only():
    need(time.monotonic()-START < 30, "thirty-second including finalization bound")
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

def kind(row):
    mode = int(row[2])
    if stat.S_ISDIR(mode): return "directory"
    if stat.S_ISREG(mode): return "regular"
    if stat.S_ISLNK(mode): return "symlink"
    return "special"

def validate_meta(row):
    need(len(row) == 11 and all(type(x) is str for x in row),
         "complete string-valued metadata11")
    need(int(row[0]) >= 0 and int(row[1]) > 0 and int(row[5]) >= 0 and
         0 <= int(row[6]) <= 9223372036854775807 and
         0 <= int(row[7]) <= 9223372036854775807,
         "finite physical metadata accounting")
    return row

def lstat_at(fd, name):
    return validate_meta(meta(call(os.stat,name,dir_fd=fd,follow_symlinks=False)))

def protection(path, name):
    if path in PROTECTED_ROOTS:
        return "explicit-current-or-protected-root: "+PROTECTED_ROOTS[path]
    lowered = name.lower()
    matches = [marker for marker in PROTECTED_MARKERS if marker in lowered]
    if matches: return "conservative-protected-name: "+",".join(matches)
    return None

def cleanup_owned():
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

def close_if_certain(fd):
    if any(row is not None and row[0] == fd and not row[2] for row in HANDLES):
        release(fd)

def anchors():
    rows = []
    root = acquire("/",DIR_FLAGS)
    initial = validate_meta(meta(call(os.fstat,root)))
    need(kind(initial) == "directory" and initial[3:5] == ["0","0"] and
         initial == meta(call(os.stat,"/",follow_symlinks=False)),
         "actual Root filesystem anchor")
    rows.append((None,"/",root,initial,"/"))
    parent = root
    path = ""
    for name in ("var","lib"):
        path += "/"+name
        before = lstat_at(parent,name)
        need(kind(before) == "directory" and before[0] == initial[0] and
             before[3] == "0", "physical Root-owned same-filesystem anchor")
        child = acquire(name,DIR_FLAGS,dir_fd=parent)
        need(meta(call(os.fstat,child)) == before == lstat_at(parent,name),
             "anchor before/open/named full11")
        rows.append((parent,name,child,before,path))
        parent = child
    return root,parent,rows

def verify_anchors(rows):
    result = []
    for parent,name,fd,before,path in rows:
        actual = validate_meta(meta(call(os.fstat,fd)))
        named = validate_meta(meta(call(os.stat,"/",follow_symlinks=False))) if parent is None else lstat_at(parent,name)
        need(actual == named == before, "complete initial/current anchor full11 unchanged")
        result.append({"path":path,"metadata11Before":before,"metadata11After":actual,
                       "nameAndDescriptorJoined":True})
    return result

def root_capacity(fd):
    value = call(os.fstatvfs,fd)
    return {"availableBytes":str(value.f_bavail*value.f_frsize),
            "freeBytes":str(value.f_bfree*value.f_frsize),
            "fragmentBytes":str(value.f_frsize),"source":"actual anchored Root fstatvfs"}

def new_state(name):
    report = {"name":name,"path":BASE+"/"+name,"state":"NOT_VISITED",
              "rootMetadata11":None,"rootMetadata11After":None,
              "counts":{"observedEntries":0,"directories":0,"regularFiles":0,
                        "symlinks":0,"special":0,"multipleLinkRegularEntries":0,
                        "uniqueInRootInodes":0,"inodesSeenInEarlierRoot":0},
              "observedBytes":{"logical":"0","allocated":"0","charged":"0",
                               "uniqueInRootAllocated":"0","firstObservedAcrossRootsAllocated":"0"},
              "excludedEntries":{},"topLevelNames":None,"metadataStream":None,
              "directoryMembershipChecks":0,"leafMetadataPairs":0,
              "recursiveTraversalComplete":False,"completeRecursiveInventory":False,
              "error":None}
    state = {"report":report,"hash":hashlib.sha256(),"streamBytes":0,
             "unique":set(),"excluded":0,"logical":0,"allocated":0,"charged":0,
             "uniqueAllocated":0,"globalAllocated":0}
    ROOT_RESULTS.append(report)
    ROOT_STATES.append(state)
    return state

def retain_row(state, relative, row, exclusion=None):
    global ENTRIES,METADATA_STREAM_BYTES,SKIP_SAMPLE_OMITTED
    check_time()
    need(ENTRIES < MAX_ENTRIES and len(os.fsencode(relative)) <= MAX_PATH_BYTES,
         "prospective global metadata-entry and relative-path bounds")
    k = kind(row)
    piece = canonical({"relativePath":relative,"kind":k,"metadata11":row,
                       "excluded":exclusion})+b"\n"
    need(len(piece) <= 16384 and METADATA_STREAM_BYTES+len(piece) <= MAX_METADATA_STREAM,
         "prospective complete metadata-hash stream bound")
    ENTRIES += 1
    METADATA_STREAM_BYTES += len(piece)
    state["hash"].update(piece)
    state["streamBytes"] += len(piece)
    report = state["report"]
    counts = report["counts"]
    counts["observedEntries"] += 1
    field = {"directory":"directories","regular":"regularFiles","symlink":"symlinks","special":"special"}[k]
    counts[field] += 1
    if k == "regular" and int(row[5]) > 1:
        counts["multipleLinkRegularEntries"] += 1
    logical,allocated = int(row[6]),int(row[7])*512
    state["logical"] += logical
    state["allocated"] += allocated
    state["charged"] += max(logical,allocated)
    identity = (row[0],row[1])
    if identity not in state["unique"]:
        state["unique"].add(identity)
        counts["uniqueInRootInodes"] += 1
        state["uniqueAllocated"] += allocated
        if identity in GLOBAL_PHYSICAL:
            counts["inodesSeenInEarlierRoot"] += 1
        else:
            need(len(GLOBAL_PHYSICAL) < MAX_ENTRIES, "bounded physical identity table")
            GLOBAL_PHYSICAL[identity] = report["name"]
            state["globalAllocated"] += allocated
    if exclusion is not None:
        state["excluded"] += 1
        report["excludedEntries"][exclusion] = report["excludedEntries"].get(exclusion,0)+1
        if len(SKIP_SAMPLES) < MAX_SKIP_SAMPLES:
            SKIP_SAMPLES.append({"root":report["name"],"relativePath":relative,
                                 "reason":exclusion,"metadata11":row})
        else:
            SKIP_SAMPLE_OMITTED += 1
    need(max(state["logical"],state["allocated"],state["charged"]) <= 18446744073709551615,
         "bounded unsigned metadata totals")
    return k

def freeze_state(state):
    report = state["report"]
    report["observedBytes"] = {
        "logical":str(state["logical"]),"allocated":str(state["allocated"]),
        "charged":str(state["charged"]),"uniqueInRootAllocated":str(state["uniqueAllocated"]),
        "firstObservedAcrossRootsAllocated":str(state["globalAllocated"])}
    report["metadataStream"] = {
        "format":"ordered canonical ASCII metadata rows plus LF; no file contents",
        "bytes":state["streamBytes"],"sha256":state["hash"].hexdigest(),
        "completeRecursiveInventory":report["completeRecursiveInventory"],
        "wholeStreamRetainedInOutput":False}
    return report

def visit_directory(state, parent, name, before, relative, depth):
    global CURRENT_PATH
    check_time()
    CURRENT_PATH = state["report"]["path"]+("/"+relative if relative else "")
    need(depth <= MAX_DEPTH and len(os.fsencode(relative)) <= MAX_PATH_BYTES,
         "fixed directory depth and path bound")
    need(kind(before) == "directory" and before[0] == ROOT_DEVICE and before[3] == "0",
         "admitted Root-owned same-device directory")
    identity = (before[0],before[1])
    need(identity not in DIRECTORY_IDENTITIES, "directory identity not previously traversed")
    DIRECTORY_IDENTITIES.add(identity)
    fd = acquire(name,DIR_FLAGS,dir_fd=parent)
    try:
        need(meta(call(os.fstat,fd)) == before == lstat_at(parent,name),
             "directory before/open/named full11")
        retain_row(state,relative,before)
        children = names(fd,CURRENT_PATH,MAX_ENTRIES)
        if relative == "":
            state["report"]["topLevelNames"] = {"count":len(children),
                                               "canonicalNamesPin":hash_bytes(canonical(children)),
                                               "wholeNamesRetainedInOutput":False}
        for child_name in children:
            check_time()
            child_relative = relative+"/"+child_name if relative else child_name
            child_path = state["report"]["path"]+"/"+child_relative
            CURRENT_PATH = child_path
            need(len(os.fsencode(child_relative)) <= MAX_PATH_BYTES,
                 "prospective child relative-path bound")
            child = lstat_at(fd,child_name)
            k = kind(child)
            excluded = protection(child_path,child_name)
            if excluded is None and child[0] != ROOT_DEVICE:
                excluded = "different-filesystem"
            if excluded is None and child[3] != "0":
                excluded = "not-Root-owned"
            if excluded is None and k == "symlink":
                excluded = "symlink-not-followed-or-read"
            if excluded is None and k == "special":
                excluded = "special-entry-metadata-only"
            if excluded is None and k == "directory" and (child[0],child[1]) in DIRECTORY_IDENTITIES:
                excluded = "repeated-directory-identity-not-descended"
            if excluded is not None or k != "directory":
                retain_row(state,child_relative,child,excluded)
                need(lstat_at(fd,child_name) == child, "same no-follow leaf or excluded metadata pair")
                state["report"]["leafMetadataPairs"] += 1
            else:
                visit_directory(state,fd,child_name,child,child_relative,depth+1)
            need(lstat_at(fd,child_name) == child, "named member full11 after its visit")
        CURRENT_PATH = state["report"]["path"]+("/"+relative if relative else "")
        need(names(fd,CURRENT_PATH,MAX_ENTRIES) == children,
             "complete directory names unchanged after descendants")
        need(meta(call(os.fstat,fd)) == before == lstat_at(parent,name),
             "complete directory descriptor/name full11 after descendants")
        state["report"]["directoryMembershipChecks"] += 1
    finally:
        close_if_certain(fd)

def inventory_root(state,base_fd):
    global CURRENT_PATH
    report = state["report"]
    name,path = report["name"],report["path"]
    CURRENT_PATH = path
    report["state"] = "OBSERVING"
    try:
        before = lstat_at(base_fd,name)
        report["rootMetadata11"] = before
        excluded = protection(path,name)
        k = kind(before)
        if excluded is None and before[0] != ROOT_DEVICE:
            excluded = "different-filesystem"
        if excluded is None and before[3] != "0":
            excluded = "not-Root-owned"
        if excluded is None and k not in ("directory","regular"):
            excluded = "symlink-not-followed-or-read" if k == "symlink" else "special-entry-metadata-only"
        if excluded is None and k == "directory" and (before[0],before[1]) in DIRECTORY_IDENTITIES:
            excluded = "repeated-directory-identity-not-descended"
        if excluded is not None:
            retain_row(state,"",before,excluded)
            report["state"] = "EXCLUDED_ROOT_METADATA_ONLY"
        elif k == "regular":
            retain_row(state,"",before)
            report["leafMetadataPairs"] += 1
            report["recursiveTraversalComplete"] = True
            report["completeRecursiveInventory"] = True
            report["state"] = "COMPLETE_REGULAR_ENTRY_METADATA_ONLY"
        else:
            visit_directory(state,base_fd,name,before,"",0)
            report["recursiveTraversalComplete"] = True
            report["completeRecursiveInventory"] = state["excluded"] == 0
            report["state"] = "COMPLETE_DIRECTORY_METADATA" if state["excluded"] == 0 else "DIRECTORY_WITH_EXPLICIT_EXCLUSIONS"
        after = lstat_at(base_fd,name)
        need(after == before, "complete selected root name metadata unchanged")
        report["rootMetadata11After"] = after
    except BaseException as error:
        report["state"] = "INCOMPLETE_RETAINED"
        report["recursiveTraversalComplete"] = False
        report["completeRecursiveInventory"] = False
        report["error"] = {"type":type(error).__name__,"message":str(error)[:800],
                           "path":CURRENT_PATH}
        raise
    finally:
        freeze_state(state)

exit_code = 1
try:
    need(sys.flags.isolated == 1 and sys.flags.dont_write_bytecode == 1 and
         sys.flags.optimize == 0 and len(sys.argv) == 1 and
         os.uname().nodename == "torah-social" and os.uname().machine == "aarch64" and
         os.getuid() == os.geteuid() == os.getgid() == os.getegid() == 0,
         "one isolated unoptimized Root Oracle source invocation")
    need(signal.getitimer(signal.ITIMER_REAL) == (0.0,0.0),
         "no active borrowed alarm; this observer installs no timer or handler")
    for name,kind_limit,soft_cap,hard_cap in (
        ("AS",resource.RLIMIT_AS,268435456,268435456),
        ("CPU",resource.RLIMIT_CPU,20,25),
        ("NOFILE",resource.RLIMIT_NOFILE,32,32),
        ("FSIZE",resource.RLIMIT_FSIZE,0,0),
        ("CORE",resource.RLIMIT_CORE,0,0)):
        before = resource.getrlimit(kind_limit)
        hard = hard_cap if before[1] == resource.RLIM_INFINITY else min(before[1],hard_cap)
        soft = min(soft_cap if before[0] == resource.RLIM_INFINITY else min(before[0],soft_cap),hard)
        resource.setrlimit(kind_limit,(soft,hard))
        applied = resource.getrlimit(kind_limit)
        need(applied == (soft,hard), "exact inherited nonraising resource limits")
        LIMITS.append({"name":name,"before":list(before),"requested":[soft_cap,hard_cap],
                       "applied":list(applied)})
    root,base_fd,anchor_rows = anchors()
    ROOT_DEVICE = anchor_rows[0][3][0]
    CAPACITY_BEFORE = root_capacity(root)
    BASE_NAMES = names(base_fd,BASE,MAX_BASE_NAMES)
    selected = [name for name in BASE_NAMES if name.startswith(PREFIXES)]
    BASE_ENUMERATION = {"count":len(BASE_NAMES),"canonicalNamesPin":hash_bytes(canonical(BASE_NAMES)),
                        "selectedCount":len(selected),"unselectedCount":len(BASE_NAMES)-len(selected),
                        "unselectedNamesRetained":False,
                        "selectedNamesWithinRootBound":selected[:MAX_ROOTS],
                        "omittedSelectedNames":max(0,len(selected)-MAX_ROOTS),
                        "completeSelectedNamesInOutput":len(selected) <= MAX_ROOTS}
    need(len(selected) <= MAX_ROOTS, "complete selected-root count within256")
    for name in selected:
        check_time()
        new_state(name)
    for state in ROOT_STATES:
        inventory_root(state,base_fd)
    after_names = names(base_fd,BASE,MAX_BASE_NAMES)
    BASE_AFTER_NAMES_PIN = hash_bytes(canonical(after_names))
    need(after_names == BASE_NAMES, "complete /var/lib direct-name set unchanged")
    ANCHOR_REPORT = verify_anchors(anchor_rows)
    CAPACITY_AFTER = root_capacity(root)
    COMPLETE = True
except BaseException as exc:
    ERROR = {"type":type(exc).__name__,"message":str(exc)[:800],"path":CURRENT_PATH}
finally:
    cleanup_owned()

closed = not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES) and \
         SCANNER[0] is None and not SCANNER[2]
exit_code = 0 if COMPLETE and ERROR is None and closed else 1
for state in ROOT_STATES:
    freeze_state(state)
known_protections = [
 {"path":path,"reason":reason,
  "nameObserved":None if BASE_NAMES is None else path[len(BASE)+1:] in BASE_NAMES,
  "selectedPrefix":path[len(BASE)+1:].startswith(PREFIXES),"descendantsEnumerated":False}
 for path,reason in sorted(PROTECTED_ROOTS.items())]
counts = {
 "selectedRoots":len(ROOT_RESULTS),
 "completeRecursiveInventoryRoots":sum(row["completeRecursiveInventory"] for row in ROOT_RESULTS),
 "excludedRootMetadataOnly":sum(row["state"] == "EXCLUDED_ROOT_METADATA_ONLY" for row in ROOT_RESULTS),
 "directoriesWithExclusions":sum(row["state"] == "DIRECTORY_WITH_EXPLICIT_EXCLUSIONS" for row in ROOT_RESULTS),
 "incompleteRoots":sum(row["state"] in ("OBSERVING","INCOMPLETE_RETAINED","NOT_VISITED") for row in ROOT_RESULTS),
 "observedEntries":ENTRIES,"uniqueObservedInodes":len(GLOBAL_PHYSICAL)}
totals = {
 "observedPathLogicalBytes":str(sum(state["logical"] for state in ROOT_STATES)),
 "observedPathAllocatedBytes":str(sum(state["allocated"] for state in ROOT_STATES)),
 "observedPathChargedBytes":str(sum(state["charged"] for state in ROOT_STATES)),
 "allocatedBytesFirstObservedAcrossSelectedRoots":str(sum(state["globalAllocated"] for state in ROOT_STATES))}
payload = {
 "schema":"pinkha-w1-root-staging-metadata-inventory-v1",
 "status":"OBSERVED_BOUNDED_METADATA_REVIEW_ONLY" if exit_code == 0 else "FAIL_REVIEW_RETAINED",
 "base":BASE,"selectionPrefixes":list(PREFIXES),"explicitProtectedRoots":known_protections,
 "conservativeProtectedNameMarkers":list(PROTECTED_MARKERS),
 "baseEnumeration":BASE_ENUMERATION,"baseAfterNamesPin":BASE_AFTER_NAMES_PIN,
 "baseNameSetUnchanged":COMPLETE,
 "anchorLineage":ANCHOR_REPORT,"rootDevice":ROOT_DEVICE,
 "roots":ROOT_RESULTS,"counts":counts,"observedTotals":totals,
 "skippedEntrySamples":SKIP_SAMPLES,"omittedSkipSamples":SKIP_SAMPLE_OMITTED,
 "metadataHashStreamBytes":METADATA_STREAM_BYTES,
 "metadataStreamsAreHashesOfObservedMetadataOnly":True,
 "fullDescendantMetadataManifestRetained":False,
 "capacityBefore":CAPACITY_BEFORE,"capacityAfter":CAPACITY_AFTER,
 "limits":LIMITS,"workSecondsLimit":25,"finalizationAbsoluteSecondsLimit":30,
 "requiredOuterSeconds":40,"guards":GUARDS,
 "bounds":{"directVarLibNames":MAX_BASE_NAMES,"selectedRoots":MAX_ROOTS,"observedEntries":MAX_ENTRIES,
           "depthBelowSelectedRoot":MAX_DEPTH,"relativePathBytes":MAX_PATH_BYTES,
           "metadataHashStreamBytes":MAX_METADATA_STREAM,"retainedSkipSamples":MAX_SKIP_SAMPLES,
           "ownedDescriptors":32,"ownedScanners":1},
 "directoryOpenPolicy":["O_RDONLY","O_DIRECTORY","O_NOFOLLOW","O_NOATIME","O_CLOEXEC"],
 "leafPolicy":"two no-follow metadata observations; no payload open or read",
 "hardlinkPolicy":"path totals can double-count shared objects; unique totals only deduplicate the observed device/inode set; no external-link exclusivity established",
 "snapshotScope":"per-entry metadata pairs and before/after directory names/full11; not an atomic global content or allocation snapshot",
 "mountTopologySurveyPerformed":False,"sameDeviceBindAliasesIndependentlyExcluded":False,
 "allOwnedDescriptorsAndIteratorsClosed":closed,"descriptorFailure":FD_FAILED,
 "uncertainOwnedDescriptors":[{"fd":x[0],"path":x[1],"uncertain":x[2]} for x in HANDLES if x is not None],
 "uncertainIterator":None if SCANNER[0] is None else {"path":SCANNER[1],"uncertain":SCANNER[2]},
 "cleanupErrors":CLOSE_ERRORS,"error":ERROR,
 "filePayloadBytesRead":0,"symlinkTargetsRead":0,"symlinksFollowed":0,"crossDeviceDescents":0,
 "procFilesRead":0,"processCensusPerformed":False,"borrowerAbsenceEstablished":False,
 "filesystemWriteCalls":0,"filesDeleted":0,"directoriesDeleted":0,"children":0,
 "signalsSentToOtherProcesses":0,"timersInstalled":0,"signalHandlersInstalled":0,
 "compilers":0,"GoQueries":0,"testEvents":0,
 "recoveryOrDuplicateBytesEstablished":False,"disposableBytesEstablished":False,
 "reclaimedBytes":0,"disposalAuthorizedByThisInventory":False,
 "requiredLaterReview":"Select exact historical roots, retain original complete ownership and terminal evidence, prove current members and recovery/nonunique status, and obtain a fresh bounded borrower/activity check plus exact owner release before any disposal.",
 "seconds":time.monotonic()-START}
wire = None
try:
    wall_only()
    raw = canonical(payload)
    need(len(raw) <= 2097152, "bounded complete original inventory payload")
    compressor = zlib.compressobj(6,zlib.DEFLATED,-15)
    compressed = b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff" + \
        compressor.compress(raw)+compressor.flush()+struct.pack("<II",zlib.crc32(raw)&0xffffffff,len(raw))
    need(0 < len(compressed) <= 131072, "bounded complete deterministic gzip inventory frame")
    outer = {"schema":"pinkha-w1-root-staging-metadata-inventory-frame-v1",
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
    wire = canonical({"schema":"pinkha-w1-root-staging-metadata-inventory-frame-v1",
                      "status":"FAIL_BOUNDED_OUTPUT","error":{"type":type(exc).__name__,
                      "message":str(exc)[:800]},"originalError":ERROR,
                      "allOwnedDescriptorsAndIteratorsClosed":closed,"cleanupErrors":CLOSE_ERRORS,
                      "filePayloadBytesRead":0,"filesDeleted":0,"children":0})+b"\n"
sys.stdout.buffer.write(wire)
sys.stdout.buffer.flush()
wall_only()
raise SystemExit(exit_code)
