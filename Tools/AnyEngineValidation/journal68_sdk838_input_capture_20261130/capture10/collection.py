MAX_RSS = 128 * 1024 * 1024

MAX_RAW = 4 * 1024 * 1024

MAX_NAMESPACES = 8000

DEADLINE = None

CAPTURE_CUSTODY = {'failed':False,'records':[[None,False,None] for _ in range(24)]}

OWNED_SIGNALS = {signal.SIGALRM,signal.SIGTERM,signal.SIGINT}

SCANNER = None

NAMESPACES = {}

ANCHOR_META = {}

ANCHORS = {}

EXPECTED_NAMESPACES = {}

SDK_ROOT = "/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate"

CLOSE_ERRORS = []

OUTPUT_ROOT = "/var/lib/pinkha-c-journal68-sdk838-inputs-20261130-capture1"

OUTPUT_NAME = "pinkha-c-journal68-sdk838-inputs-20261130-capture1"

OUTPUT_FILE = "inputs.json.gz"

OUTPUT_PARENT_OWNER = ["2049", "83657", "16877", "0", "0"]

ROOT_LIVE_FLOOR = 1024 * 1024 * 1024

OUTPUT_RESERVE = 8 * 1024 * 1024

MAX_GZIP = 4 * 1024 * 1024

OUTPUT_ADMITTED = False

OUTPUT_LAST_GUARD = 0.0

OUTPUT_ANCESTORS = {}

OUTPUT_CREATED = []

OUTPUT_ROOT_OWNER = None

OUTPUT_ROOT_BEFORE_CONTENT = None

OUTPUT_CREATION_ATTEMPTS = []

def demand(ok, message):
    if not ok:
        raise RuntimeError(message)

def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=True,
                      separators=(",", ":")).encode("ascii")

def identity(st):
    return [str(v) for v in (st.st_dev, st.st_ino, st.st_mode, st.st_uid,
            st.st_gid, st.st_nlink, st.st_size, st.st_blocks,
            st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]

def check():
    demand(time.monotonic() < DEADLINE, "45-second source-observation deadline")
    demand(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= MAX_RSS,
           "128-MiB parent RSS observation bound")
    if OUTPUT_ADMITTED and time.monotonic() - OUTPUT_LAST_GUARD >= 0.1:
        root_output_guard()

def custody_error(label, error):
    CAPTURE_CUSTODY['failed'] = True
    if len(CLOSE_ERRORS) < 48:
        CLOSE_ERRORS.append(label + ": " + type(error).__name__ + ": " + str(error)[:160])

def custody():
    held = [r for r in CAPTURE_CUSTODY['records'] if r[0] is not None]
    return {"ownedDescriptors":len(held),"ownedScanners":int(SCANNER is not None),
        "uncertainDescriptors":[r[0] for r in held if r[1]],
        "uncertainScannerClose":SCANNER is not None and SCANNER["uncertainClose"],
        "failed":CAPTURE_CUSTODY['failed'],"closeErrors":list(CLOSE_ERRORS),
        "allClosed":not held and SCANNER is None and
            not CAPTURE_CUSTODY['failed'] and not CLOSE_ERRORS}

def open_owned(path, flags, dir_fd=None, mode=0o777):
    check()
    demand(not CAPTURE_CUSTODY['failed'], "no acquisition after capture custody failure")
    record = None
    try:
        demand(sum(r[0] is not None for r in CAPTURE_CUSTODY['records']) +
               int(SCANNER is not None) < 24, "owned descriptor and scanner bound")
        for candidate in CAPTURE_CUSTODY['records']:
            if candidate[0] is None:
                record = candidate
                break
        demand(record is not None, "preallocated capture descriptor record")
        record[1] = False
        record[2] = None
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            record[0] = os.open(path, flags | os.O_CLOEXEC, mode, dir_fd=dir_fd)
            os.set_inheritable(record[0], False)
            return record[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        custody_error("owned acquisition", error)
        raise

def close_owned(fd):
    record = None
    try:
        for candidate in CAPTURE_CUSTODY['records']:
            if candidate[0] is not None and candidate[0] == fd:
                record = candidate
                break
        demand(record is not None, "only a registered capture descriptor is closed")
        demand(not record[1], "never retry an uncertain numeric descriptor")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            record[1] = True
            os.close(fd)
            record[0] = None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        if record is not None and record[2] is None:
            record[2] = error
        custody_error("owned descriptor", error)
        raise

def close_scanner():
    global SCANNER
    if SCANNER is None:
        return
    try:
        demand(not SCANNER["uncertainClose"], "never retry an uncertain iterator")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            SCANNER["uncertainClose"] = True
            SCANNER["iterator"].close()
            SCANNER = None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        custody_error("owned scanner", error)
        raise

def cleanup_owned(fds=None):
    first_error = None
    previous = None
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        if fds is None and SCANNER is not None and not SCANNER["uncertainClose"]:
            try:
                close_scanner()
            except BaseException as error:
                first_error = error
        for record in reversed(CAPTURE_CUSTODY['records']):
            fd = record[0]
            if fd is None or (fds is not None and fd not in fds):
                continue
            if record[1]:
                if first_error is None:
                    first_error = RuntimeError("uncertain descriptor retained without retry")
                continue
            try:
                close_owned(fd)
            except BaseException as error:
                if first_error is None:
                    first_error = error
    except BaseException as error:
        if first_error is None:
            first_error = error
    finally:
        if previous is not None:
            try:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            except BaseException as error:
                if first_error is None:
                    first_error = error
    if first_error is not None:
        custody_error("independent cleanup", first_error)
        raise RuntimeError("capture cleanup failed; retained custody " + repr(custody())) from first_error

def scan_names(fd, limit):
    global SCANNER
    check()
    demand(not CAPTURE_CUSTODY['failed'] and SCANNER is None and
           sum(r[0] is not None for r in CAPTURE_CUSTODY['records']) < 24,
           "one scanner within the original combined handle bound")
    entry = {"iterator":None,"uncertainClose":False}
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            SCANNER = entry
            try:
                entry["iterator"] = os.scandir(fd)
            except BaseException:
                SCANNER = None
                raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        custody_error("scanner acquisition", error)
        raise
    found = []
    try:
        for item in entry["iterator"]:
            check()
            demand(len(found) < limit, "fixed name bound before collection")
            found.append(item.name)
    finally:
        close_scanner()
    return found

def remember_directory(path, meta):
    demand(stat.S_ISDIR(int(meta[2])), "non-directory ancestor")
    demand(path in EXPECTED_NAMESPACES, "outside the exact finite namespace union")
    owner = meta[:5]
    expected = EXPECTED_NAMESPACES[path]
    if expected is None:
        demand(path.startswith(SDK_ROOT + "/") and owner[0] == "2049" and
               owner[2:] == ["16832","0","0"],
               "first current private SDK descendant owner under the qualified root")
    else:
        demand(owner == expected, "qualified namespace owner mismatch: " + path)
    if path not in NAMESPACES:
        demand(len(NAMESPACES) < MAX_NAMESPACES, "namespace identity count bound")
        NAMESPACES[path] = list(meta)
    demand(NAMESPACES[path] == meta, "current full11 ancestor changed: " + path)
    if path in ANCHORS:
        demand(owner == ANCHORS[path], "fixed source root owner mismatch: " + path)
        if path not in ANCHOR_META:
            ANCHOR_META[path] = list(meta)
        demand(ANCHOR_META[path] == meta, "source root full metadata changed: " + path)

def directory_flags():
    return os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC

def parent_fd(path):
    demand(path.startswith("/") and "//" not in path and
           all(p not in ("", ".", "..") for p in path.split("/")[1:]),
           "noncanonical fixed path")
    parts = path.split("/")[1:]
    scope = [r for r in CAPTURE_CUSTODY['records'] if r[0] is None]
    try:
        fd = open_owned("/", directory_flags())
        root_meta = identity(os.fstat(fd))
        demand(root_meta == identity(os.stat("/", follow_symlinks=False)),
               "root open/name full11")
        remember_directory("/", root_meta)
        built = ""
        for name in parts[:-1]:
            check()
            before = identity(os.stat(name, dir_fd=fd, follow_symlinks=False))
            demand(stat.S_ISDIR(int(before[2])), "symlink/non-directory ancestor")
            nxt = open_owned(name, directory_flags(), fd)
            demand(identity(os.fstat(nxt)) == before ==
                   identity(os.stat(name, dir_fd=fd, follow_symlinks=False)),
                   "ancestor before/open/name full11")
            built += "/" + name
            remember_directory(built, before)
            close_owned(fd)
            fd = nxt
        return fd, parts[-1]
    except BaseException:
        cleanup_owned(tuple(r[0] for r in scope if r[0] is not None))
        raise

def root_output_guard(reserve=0):
    global OUTPUT_LAST_GUARD
    st = os.statvfs("/")
    free = st.f_bavail * st.f_frsize
    demand(free >= ROOT_LIVE_FLOOR + reserve,
           "ROOT live floor or exact remaining-output reservation")
    OUTPUT_LAST_GUARD = time.monotonic()
    return free

def output_parent():
    scope = [r for r in CAPTURE_CUSTODY['records'] if r[0] is None]
    try:
        fd = open_owned("/", directory_flags())
        built = "/"
        meta = identity(os.fstat(fd))
        demand(meta == identity(os.stat("/",follow_symlinks=False)), "output root open/name full11")
        owner = meta[:5]
        if built not in OUTPUT_ANCESTORS:
            OUTPUT_ANCESTORS[built] = owner
        demand(OUTPUT_ANCESTORS[built] == owner, "output ancestor owner changed")
        for name in ("var","lib"):
            check()
            before = identity(os.stat(name,dir_fd=fd,follow_symlinks=False))
            demand(stat.S_ISDIR(int(before[2])), "output ancestor is not a directory")
            nxt = open_owned(name,directory_flags(),fd)
            demand(identity(os.fstat(nxt)) == before ==
                   identity(os.stat(name,dir_fd=fd,follow_symlinks=False)),
                   "output ancestor before/open/name full11")
            built = "/" + name if built == "/" else built + "/" + name
            owner = before[:5]
            if built not in OUTPUT_ANCESTORS:
                OUTPUT_ANCESTORS[built] = owner
            demand(OUTPUT_ANCESTORS[built] == owner, "output ancestor owner changed")
            close_owned(fd)
            fd = nxt
        demand(identity(os.fstat(fd))[:5] == OUTPUT_PARENT_OWNER,
               "fixed /var/lib parent owner mismatch")
        return fd
    except BaseException:
        cleanup_owned(tuple(r[0] for r in scope if r[0] is not None))
        raise

def output_absent(parent):
    try:
        os.stat(OUTPUT_NAME, dir_fd=parent, follow_symlinks=False)
    except FileNotFoundError:
        return
    raise RuntimeError("exclusive capture root already exists")

def output_preflight():
    global OUTPUT_ADMITTED, OUTPUT_ROOT_OWNER, OUTPUT_ROOT_BEFORE_CONTENT
    parent = output_parent()
    directory = None
    try:
        output_absent(parent)
        before = identity(os.fstat(parent))
        free = root_output_guard(OUTPUT_RESERVE)
        OUTPUT_CREATION_ATTEMPTS.append(OUTPUT_ROOT)
        previous = signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
        try:
            os.mkdir(OUTPUT_NAME,0o700,dir_fd=parent)
            OUTPUT_CREATED.append(OUTPUT_ROOT)
            created_before = identity(os.stat(OUTPUT_NAME,dir_fd=parent,follow_symlinks=False))
            demand(created_before[0] == "2049" and stat.S_ISDIR(int(created_before[2])) and
                   created_before[3:6] == ["0","0","2"],
                   "new named directory owner/type before any normalization")
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        directory = open_owned(OUTPUT_NAME,directory_flags(),parent)
        demand(identity(os.fstat(directory)) == created_before ==
               identity(os.stat(OUTPUT_NAME,dir_fd=parent,follow_symlinks=False)),
               "new directory before/open/name full11 before normalization")
        os.fchown(directory,0,0)
        os.fchmod(directory,0o700)
        root_meta = identity(os.fstat(directory))
        demand(root_meta[:2] == created_before[:2] and root_meta ==
               identity(os.stat(OUTPUT_NAME,dir_fd=parent,follow_symlinks=False)),
               "same created inode and full named identity after normalization")
        demand(root_meta[0] == "2049" and root_meta[2] == str(stat.S_IFDIR | 0o700) and
               root_meta[3:6] == ["0","0","2"], "new private empty capture directory")
        demand(scan_names(directory,0) == [], "exclusive output directory is empty")
        demand(root_meta == identity(os.fstat(directory)) ==
               identity(os.stat(OUTPUT_NAME,dir_fd=parent,follow_symlinks=False)),
               "empty capture directory before/open/name full11")
        OUTPUT_ROOT_OWNER = root_meta[:5]
        OUTPUT_ROOT_BEFORE_CONTENT = list(root_meta)
        charged = max(int(root_meta[6]),int(root_meta[7]) * 512)
        demand(charged <= OUTPUT_RESERVE, "initial owned directory within8MiB")
        os.fsync(directory)
        os.fsync(parent)
        after = identity(os.fstat(parent))
        demand(after[:5] == OUTPUT_PARENT_OWNER, "output parent owner survives creation")
        root_output_guard()
        OUTPUT_ADMITTED = True
        return {"path":OUTPUT_ROOT,"parentMetadata11BeforeCreation":before,
                "parentMetadata11AtSourceEpoch":after,"parentOwner5":OUTPUT_PARENT_OWNER,
                "createdDirectoryMetadata11BeforeNormalization":created_before,
                "initialDirectoryMetadata11":root_meta,"initialOwnedAllocatedBytes":charged,
                "initialRootFreeBytes":free,"initialRequiredFreeBytes":ROOT_LIVE_FLOOR + OUTPUT_RESERVE,
                "absentBeforeSourcePayload":True,"created":True,
                "createdBeforeSourceNamespaceBaselines":True,
                "fsyncEmptyDirectoryAndParentBeforeSourceEpoch":True}
    finally:
        cleanup_owned((directory,parent))

def owned_output_state(directory):
    check()
    root_meta = identity(os.fstat(directory))
    demand(root_meta[:5] == OUTPUT_ROOT_OWNER and root_meta[5] == "2",
           "capture root owner/link count")
    names = scan_names(directory,1)
    demand(names == [OUTPUT_FILE], "closed owned output names")
    file_meta = identity(os.stat(OUTPUT_FILE,dir_fd=directory,follow_symlinks=False))
    demand(stat.S_ISREG(int(file_meta[2])) and file_meta[0] == "2049" and
           file_meta[2] == str(stat.S_IFREG | 0o600) and
           file_meta[3:6] == ["0","0","1"], "capture file mode/owner/type")
    charged = max(int(root_meta[6]),int(root_meta[7]) * 512) + \
              max(int(file_meta[6]),int(file_meta[7]) * 512)
    demand(charged <= OUTPUT_RESERVE, "8-MiB total owned output allocation")
    return root_meta,file_meta,charged

def persist_capture(result):
    check()
    raw = canonical(result)
    demand(len(raw) <= MAX_RAW, "complete raw result exceeds4MiB")
    zipped = gzip.compress(raw, compresslevel=9, mtime=0)
    demand(len(zipped) <= MAX_GZIP, "complete gzip exceeds4MiB")
    gzip_hash = hashlib.sha256(zipped).hexdigest()
    raw_hash = hashlib.sha256(raw).hexdigest()
    reserve = ((len(zipped) + 4095) // 4096) * 4096 + 65536
    demand(reserve <= OUTPUT_RESERVE, "bounded staging reservation")
    root_output_guard(reserve)
    parent = output_parent()
    directory = None
    writer = None
    reader = None
    try:
        demand(OUTPUT_ADMITTED and OUTPUT_ROOT_BEFORE_CONTENT is not None,
               "exclusive output directory was created before the source epoch")
        directory = open_owned(OUTPUT_NAME, directory_flags(), parent)
        demand(identity(os.fstat(directory)) == OUTPUT_ROOT_BEFORE_CONTENT ==
               identity(os.stat(OUTPUT_NAME,dir_fd=parent,follow_symlinks=False)),
               "same empty output directory at persistence")
        demand(scan_names(directory,0) == [], "no output content before exclusive creation")
        OUTPUT_CREATION_ATTEMPTS.append(OUTPUT_ROOT + "/" + OUTPUT_FILE)
        previous = signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
        try:
            writer = open_owned(OUTPUT_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                                os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC,
                                directory, 0o600)
            OUTPUT_CREATED.append(OUTPUT_ROOT + "/" + OUTPUT_FILE)
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        os.fchown(writer, 0, 0)
        os.fchmod(writer, 0o600)
        offset = 0
        while offset < len(zipped):
            check()
            remaining = len(zipped) - offset
            root_output_guard(((remaining + 4095) // 4096) * 4096)
            written = os.write(writer, zipped[offset:offset + 65536])
            demand(written > 0, "short gzip write")
            offset += written
        os.fsync(writer)
        written_meta = identity(os.fstat(writer))
        demand(int(written_meta[6]) == len(zipped), "complete gzip file length")
        close_owned(writer)
        writer = None
        os.fsync(directory)
        os.fsync(parent)
        reader = open_owned(OUTPUT_FILE, os.O_RDONLY | os.O_NOFOLLOW |
                            os.O_NOATIME | os.O_CLOEXEC, directory)
        demand(identity(os.fstat(reader)) == written_meta, "gzip before/open full11")
        h = hashlib.sha256()
        seen = 0
        while True:
            check()
            data = os.read(reader, min(65536, len(zipped) - seen + 1))
            if not data:
                break
            seen += len(data)
            demand(seen <= len(zipped), "gzip readback grew")
            h.update(data)
        demand(seen == len(zipped) and h.hexdigest() == gzip_hash,
               "whole gzip NOATIME readback")
        demand(identity(os.fstat(reader)) == written_meta, "gzip after-read full11")
        close_owned(reader)
        reader = None
        root_meta, file_meta, charged = owned_output_state(directory)
        demand(file_meta == written_meta, "gzip path/readback full11")
        root_output_guard()
        return {"path":OUTPUT_ROOT + "/" + OUTPUT_FILE,"bytes":len(zipped),
                "sha256":gzip_hash,"metadata11":file_meta,"rawBytes":len(raw),
                "rawSHA256":raw_hash,"codec":"gzip",
                "directoryMetadata11":root_meta,"rootOwner5":OUTPUT_ROOT_OWNER,
                "ownedAllocatedBytes":charged,"readbackBytes":seen,
                "fsyncFileDirectoryAndParent":True,
                "wholeNOATIMEReadbackAndMetadataEqual":True}
    finally:
        cleanup_owned((reader,writer,directory,parent))

def final_capture(capture):
    parent = output_parent()
    directory = None
    fd = None
    try:
        directory = open_owned(OUTPUT_NAME, directory_flags(), parent)
        root_meta, file_meta, charged = owned_output_state(directory)
        demand(root_meta == capture["directoryMetadata11"] and
               file_meta == capture["metadata11"] and
               charged == capture["ownedAllocatedBytes"], "final owned capture full metadata")
        fd = open_owned(OUTPUT_FILE, os.O_RDONLY | os.O_NOFOLLOW |
                        os.O_NOATIME | os.O_CLOEXEC, directory)
        demand(identity(os.fstat(fd)) == capture["metadata11"],
               "final capture descriptor identity")
        root_output_guard()
    finally:
        cleanup_owned((fd,directory,parent))

