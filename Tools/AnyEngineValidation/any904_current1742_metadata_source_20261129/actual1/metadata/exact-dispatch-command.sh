/usr/bin/python3 -I -B -c 'import sys
sys.dont_write_bytecode = True
import os, stat, json, hashlib, signal, time, resource
PIN = {"parent":["2049","2911152","16832","0","0","2","4096","8","1795992589504636098","1795992589508636122","1795992589508636122"],"files":[{"bytes":56178,"fullMetadata11":["2049","2911181","33152","0","0","1","56178","112","1795992589504636098","1795992589505823145","1795992589505823145"],"gitBlob":"414321c9d11dbbdc47edf64b8d0edfdb32eeae88","path":"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata-preparation1/qualify_metadata_any904.py","sha256":"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015"},{"bytes":2090781,"fullMetadata11":["2049","2911231","33152","0","0","1","2090781","4088","1795992589508636122","1795992589509636127","1795992589509636127"],"gitBlob":"bfe9b60edd9a0e97d907f3ec721b248318488b07","path":"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata-preparation1/source-packet.json","sha256":"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a"}]}  # Genuine original successful ANY904 installer observation.
EXPECTED_FILES = json.loads("[{\"name\":\"qualify_metadata_any904.py\",\"gitBlob\":\"414321c9d11dbbdc47edf64b8d0edfdb32eeae88\",\"bytes\":56178,\"sha256\":\"2841aad13d6aa736a38c5e7d3b98a0284de020ca39de1fd2535acdbd588dc015\"},{\"name\":\"source-packet.json\",\"gitBlob\":\"bfe9b60edd9a0e97d907f3ec721b248318488b07\",\"bytes\":2090781,\"sha256\":\"06bf6643b6ed449cf3c92b71f907803a5abb8ca7d583b5d4a401ef11bb8d2d7a\"}]")
PREP = "/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata-preparation1"
START = time.monotonic()
HANDLES = [None] * 32
FD_FAILED = False
CLOSE_ERRORS = []
ENTRY_ERROR = None
STOP = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
LINKS = []
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
def need(ok, message):
    if not ok:
        raise RuntimeError("ANY904 exact bootstrap: " + message)
def full(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def check_time():
    need(time.monotonic() - START < 10, "ten-second pre-execution bound")
def alarm(number, frame):
    raise TimeoutError("ANY904 bootstrap deadline")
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
def opened(parent, name, owner):
    check_time()
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    need(stat.S_ISDIR(before.st_mode) and full(before)[:5] == owner, "physical ancestor owner")
    fd = acquire(name, FLAGS, dir_fd=parent)
    need(full(os.fstat(fd))[:5] == owner and full(os.stat(name, dir_fd=parent, follow_symlinks=False))[:5] == owner, "physical ancestor binding")
    LINKS.append((parent,name,fd,owner))
    return fd
def names(fd):
    check_time()
    result = []
    with os.scandir(fd) as iterator:
        for entry in iterator:
            check_time()
            need(len(result) < 2, "bounded exact preparation discovery")
            result.append(os.fsencode(entry.name))
    result.sort()
    need(result == [b"qualify_metadata_any904.py",b"source-packet.json"], "exact preparation names")
    return result
need(os.geteuid() == 0 and os.getegid() == 0 and os.uname().nodename == "torah-social", "authorized Root/Oracle")
need(sys.flags.isolated == 1 and sys.flags.optimize == 0 and sys.dont_write_bytecode, "isolated unoptimized no-bytecode Python")
need(sys.argv == ["-c"], "exact Python -I -B -c entry invocation")
need(type(PIN) is dict and set(PIN) == {"parent","files"} and
     type(PIN["parent"]) is list and len(PIN["parent"]) == 11 and
     all(type(x) is str and x.isdigit() for x in PIN["parent"]) and
     PIN["parent"][0] == "2049" and PIN["parent"][2:5] == ["16832","0","0"],
     "actual successful installer full11 binding is mandatory")
need(type(PIN["files"]) is list and len(PIN["files"]) == 2,
     "exact two actual installed file observations")
for expected,row in zip(EXPECTED_FILES,PIN["files"]):
    need(type(row) is dict and set(row) == {"path", "bytes", "sha256", "gitBlob", "fullMetadata11"} and row.get("path") == PREP + "/" + expected["name"] and
         all(row.get(key) == expected[key] for key in ("bytes","sha256","gitBlob")),
         "actual installation binds only the frozen current control sources")
    meta = row.get("fullMetadata11")
    need(type(meta) is list and len(meta) == 11 and
         all(type(x) is str and x.isdigit() for x in meta) and
         meta[0] == "2049" and meta[2:7] == ["33152","0","0","1",str(expected["bytes"])],
         "actual installed full11 mode/owner/length")

# The controller keeps its original CPU/AS/FSIZE policy. Reject tighter
# inherited limits that it would otherwise increase; never relax that parent.
for kind, soft_required, hard_required in (
        (resource.RLIMIT_AS, 268435456, 4294967296),
        (resource.RLIMIT_CPU, 60, 60),
        (resource.RLIMIT_FSIZE, 16777216, 16777216)):
    before = resource.getrlimit(kind)
    need((before[0] == resource.RLIM_INFINITY or before[0] >= soft_required) and
         (before[1] == resource.RLIM_INFINITY or before[1] >= hard_required),
         "inherited original controller resource headroom")
for kind, wanted in ((resource.RLIMIT_AS, (268435456,4294967296)),
                     (resource.RLIMIT_CPU, (60,60)),
                     (resource.RLIMIT_CORE, (0,0))):
    before = resource.getrlimit(kind)
    applied = tuple(cap if old == resource.RLIM_INFINITY else min(old, cap)
                    for old, cap in zip(before, wanted))
    resource.setrlimit(kind, applied)
    need(resource.getrlimit(kind) == applied, "exact preserved-or-lowered entry limits")
for number in STOP:
    signal.signal(number, alarm)
signal.pthread_sigmask(signal.SIG_UNBLOCK, STOP)
signal.setitimer(signal.ITIMER_REAL,10)
controller = None
controller_path = None
try:
    root = acquire("/",FLAGS)
    need(full(os.fstat(root))[:5] == ["2049","2","16877","0","0"], "ROOT owner")
    var = opened(root,b"var",["2049","83656","16877","0","0"])
    lib = opened(var,b"lib",["2049","83657","16877","0","0"])
    prep = opened(lib,b"pinkha-w1-structural-native56-current1742-20261129-metadata-preparation1",PIN["parent"][:5])
    need(full(os.fstat(prep)) == PIN["parent"], "actual installer complete preparation identity")
    names(prep)
    for row in PIN["files"]:
        check_time()
        name = os.fsencode(row["path"].rsplit("/",1)[1])
        need(row["path"] == PREP + "/" + os.fsdecode(name), "closed installed path")
        before = os.stat(name, dir_fd=prep, follow_symlinks=False)
        need(full(before) == row["fullMetadata11"] and stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and stat.S_IMODE(before.st_mode) == 0o600, "actual whole installed identity")
        fd = acquire(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=prep)
        try:
            need(full(os.fstat(fd)) == row["fullMetadata11"], "opened installed identity")
            data = bytearray()
            while len(data) <= row["bytes"]:
                check_time()
                part = os.read(fd,min(65536,row["bytes"]+1-len(data)))
                if not part:
                    break
                data.extend(part)
                need(len(data) <= row["bytes"], "exact installed read ceiling")
            body = bytes(data)
            need(len(body) == row["bytes"] and hashlib.sha256(body).hexdigest() == row["sha256"], "whole source SHA256 and bytes")
            need(hashlib.sha1(("blob "+str(len(body))+"\x00").encode("ascii")+body).hexdigest() == row["gitBlob"], "whole Git blob identity")
            need(full(os.fstat(fd)) == row["fullMetadata11"] and full(os.stat(name,dir_fd=prep,follow_symlinks=False)) == row["fullMetadata11"], "installed full11 unchanged")
            if name == b"qualify_metadata_any904.py":
                controller = compile(body,row["path"],"exec",dont_inherit=True,optimize=0)
                controller_path = row["path"]
        finally:
            release(fd)
    names(prep)
    need(full(os.fstat(prep)) == PIN["parent"] and full(os.stat(b"pinkha-w1-structural-native56-current1742-20261129-metadata-preparation1",dir_fd=lib,follow_symlinks=False)) == PIN["parent"], "preparation final full11")
    for parent,name,fd,owner in LINKS:
        need(full(os.fstat(fd))[:5] == owner and full(os.stat(name,dir_fd=parent,follow_symlinks=False))[:5] == owner, "all physical ancestor bindings")
    need(full(os.fstat(root))[:5] == ["2049","2","16877","0","0"] and full(os.lstat("/"))[:5] == ["2049","2","16877","0","0"], "ROOT final binding")
    need(controller is not None and controller_path == PREP + "/qualify_metadata_any904.py", "only reviewed controller compiled")
    os.fchdir(lib)
    check_time()
except BaseException as error:
    ENTRY_ERROR = error
finally:
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        for row in reversed(HANDLES):
            if row is not None and row[0] is not None and not row[2]:
                try:
                    release(row[0])
                except BaseException:
                    pass
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
if ENTRY_ERROR is not None:
    raise ENTRY_ERROR
need(not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES),
     "all original entry descriptors positively closed before controller execution")
check_time()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,signal.SIG_DFL)
sys.argv = [controller_path]
exec(controller,{"__name__":"__main__","__file__":controller_path,"__builtins__":__builtins__})
'