import sys
sys.dont_write_bytecode = True
import os, stat, json, hashlib, signal, time, resource
PIN = json.loads("{\"parent\":[\"2049\",\"2898356\",\"16832\",\"0\",\"0\",\"2\",\"4096\",\"8\",\"1795936716792667146\",\"1795936716802667205\",\"1795936716802667205\"],\"files\":[{\"bytes\":46307,\"fullMetadata11\":[\"2049\",\"2898357\",\"33152\",\"0\",\"0\",\"1\",\"46307\",\"96\",\"1795936716793667152\",\"1795936716793667152\",\"1795936716793667152\"],\"gitBlob\":\"8a137825159ecc81173f0742e4cc8dbadf62b191\",\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata-preparation1/qualify_metadata827.py\",\"sha256\":\"e17e3ae5f88308ff0ab06b1d781c9f4b03cfe86b966530481cc7e74bb02ef1c8\"},{\"bytes\":1199797,\"fullMetadata11\":[\"2049\",\"2898358\",\"33152\",\"0\",\"0\",\"1\",\"1199797\",\"2344\",\"1795936716802667205\",\"1795936716803667211\",\"1795936716803667211\"],\"gitBlob\":\"af102096624f860372cf71702a5e7fcf1c2a6c5d\",\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata-preparation1/source-packet.json\",\"sha256\":\"96df5d46af15f9d9147f5a6e4d80def942ac8a841a72e127c5005a17f09d7e1d\"}]}")
PREP = "/var/lib/pinkha-w1-structural-sdk827-20261129-metadata-preparation1"
START = time.monotonic()
HANDLES = []
LINKS = []
FLAGS = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC
def need(ok, message):
    if not ok:
        raise RuntimeError("SDK827 exact bootstrap: " + message)
def full(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def check_time():
    need(time.monotonic() - START < 10, "ten-second pre-execution bound")
def alarm(number, frame):
    raise TimeoutError("SDK827 bootstrap deadline")
def opened(parent, name, owner):
    check_time()
    before = os.stat(name, dir_fd=parent, follow_symlinks=False)
    need(stat.S_ISDIR(before.st_mode) and full(before)[:5] == owner, "physical ancestor owner")
    fd = os.open(name, FLAGS, dir_fd=parent)
    HANDLES.append(fd)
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
    need(result == [b"qualify_metadata827.py",b"source-packet.json"], "exact preparation names")
    return result
need(os.geteuid() == 0 and os.getegid() == 0 and os.uname().nodename == "torah-social", "authorized Root/Oracle")
need(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode Python")
need(len(sys.argv) == 1, "closed bootstrap arguments")
resource.setrlimit(resource.RLIMIT_AS,(268435456,4294967296))
resource.setrlimit(resource.RLIMIT_CPU,(60,60))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
controller = None
controller_path = None
try:
    root = os.open("/",FLAGS)
    HANDLES.append(root)
    need(full(os.fstat(root))[:5] == ["2049","2","16877","0","0"], "ROOT owner")
    var = opened(root,b"var",["2049","83656","16877","0","0"])
    lib = opened(var,b"lib",["2049","83657","16877","0","0"])
    prep = opened(lib,b"pinkha-w1-structural-sdk827-20261129-metadata-preparation1",PIN["parent"][:5])
    need(full(os.fstat(prep)) == PIN["parent"], "actual installer complete preparation identity")
    names(prep)
    for row in PIN["files"]:
        check_time()
        name = os.fsencode(row["path"].rsplit("/",1)[1])
        need(row["path"] == PREP + "/" + os.fsdecode(name), "closed installed path")
        before = os.stat(name, dir_fd=prep, follow_symlinks=False)
        need(full(before) == row["fullMetadata11"] and stat.S_ISREG(before.st_mode) and before.st_nlink == 1 and stat.S_IMODE(before.st_mode) == 0o600, "actual whole installed identity")
        fd = os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=prep)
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
            if name == b"qualify_metadata827.py":
                controller = compile(body,row["path"],"exec")
                controller_path = row["path"]
        finally:
            os.close(fd)
    names(prep)
    need(full(os.fstat(prep)) == PIN["parent"] and full(os.stat(b"pinkha-w1-structural-sdk827-20261129-metadata-preparation1",dir_fd=lib,follow_symlinks=False)) == PIN["parent"], "preparation final full11")
    for parent,name,fd,owner in LINKS:
        need(full(os.fstat(fd))[:5] == owner and full(os.stat(name,dir_fd=parent,follow_symlinks=False))[:5] == owner, "all physical ancestor bindings")
    need(full(os.fstat(root))[:5] == ["2049","2","16877","0","0"] and full(os.lstat("/"))[:5] == ["2049","2","16877","0","0"], "ROOT final binding")
    need(controller is not None and controller_path == PREP + "/qualify_metadata827.py", "only reviewed controller compiled")
    os.fchdir(lib)
    check_time()
finally:
    for fd in reversed(HANDLES):
        os.close(fd)
    HANDLES.clear()
check_time()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,signal.SIG_DFL)
sys.argv = [controller_path]
exec(controller,{"__name__":"__main__","__file__":controller_path,"__builtins__":__builtins__})
