import base64, datetime, hashlib, json, os, resource, signal, stat
PATH = "/var/lib/pinkha-root-t2-linux-20261126/build1/BUILD-RESULT.json"
EXPECTED_BYTES = 2770
def ident(st):
    return [st.st_dev, st.st_ino, st.st_mode, st.st_uid, st.st_gid, st.st_nlink, st.st_size, st.st_blocks, st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns]
def require(value, message):
    if not value:
        raise RuntimeError(message)
def expired(signum, frame):
    raise TimeoutError("fixed read deadline")
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
resource.setrlimit(resource.RLIMIT_AS, (134217728, 134217728))
resource.setrlimit(resource.RLIMIT_NOFILE, (24, 24))
resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))
signal.signal(signal.SIGALRM, expired)
signal.alarm(8)
fds = []
result = {"schema": "pinkha-fixed-build-result-noatime-read-v1", "path": PATH, "expectedBytes": EXPECTED_BYTES, "status": "FAIL"}
try:
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME
    parent = os.open("/", flags | os.O_DIRECTORY)
    fds.append(parent)
    for component in ("var", "lib", "pinkha-root-t2-linux-20261126", "build1"):
        parent = os.open(component, flags | os.O_DIRECTORY, dir_fd=parent)
        fds.append(parent)
    before_stat = os.stat("BUILD-RESULT.json", dir_fd=parent, follow_symlinks=False)
    before = ident(before_stat)
    require(stat.S_ISREG(before_stat.st_mode), "target is not a regular file")
    require(before_stat.st_nlink == 1 and before_stat.st_size == EXPECTED_BYTES, "target link count or exact byte length mismatch")
    fd = os.open("BUILD-RESULT.json", flags, dir_fd=parent)
    fds.append(fd)
    opened = ident(os.fstat(fd))
    require(opened == before, "full identity changed between before and open")
    chunks = []
    count = 0
    while True:
        block = os.read(fd, EXPECTED_BYTES + 1 - count)
        if not block:
            break
        chunks.append(block)
        count += len(block)
        require(count <= EXPECTED_BYTES, "target exceeds fixed byte length")
    raw = b"".join(chunks)
    require(len(raw) == EXPECTED_BYTES, "target read length mismatch")
    after = ident(os.fstat(fd))
    final = ident(os.stat("BUILD-RESULT.json", dir_fd=parent, follow_symlinks=False))
    absolute_final = ident(os.lstat(PATH))
    require(before == opened == after == final == absolute_final, "full 11-field identity mismatch")
    result.update(status="PASS_FIXED_BUILD_RESULT_READONLY_CAPTURE", bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(), gitBlobSHA=hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest(), contentBase64=base64.b64encode(raw).decode("ascii"), metadataFields=["dev","ino","mode","uid","gid","nlink","size","blocks","atime_ns","mtime_ns","ctime_ns"], before=before, opened=opened, after=after, final=final, absoluteFinal=absolute_final, all11Exact=True, noAtime=True, noFollowEveryAncestorAndFile=True, payloadFilesRead=1, payloadBytesRead=len(raw), namespaceWrites=0, childrenCreated=0, completedUTC=datetime.datetime.now(datetime.timezone.utc).isoformat())
finally:
    for fd in reversed(fds):
        os.close(fd)
encoded = json.dumps(result, ensure_ascii=True, separators=(",", ":")) + "\n"
require(len(encoded.encode("utf-8")) <= 16384, "bounded output overflow")
print(encoded, end="", flush=True)
