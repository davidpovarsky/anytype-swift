import os, stat, hashlib, json, resource, time, zlib, base64
resource.setrlimit(resource.RLIMIT_AS, (128 << 20, 128 << 20))
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
path = "/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source/.runtime-artifacts/sdk-source/internal/spaceimpl/payloads.go"
expected_bytes = 25875
expected_sha = "1a595a9cfd2b493cebf8e5d82bb66aa7110f22390167896809ac59bc7ed12fc1"
def identity(s):
    return {k: getattr(s, k) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns")}
fds = []
parents = []
started = time.monotonic()
try:
    fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME)
    fds.append(fd)
    parents.append(identity(os.fstat(fd)))
    parts = path.strip("/").split("/")
    for part in parts[:-1]:
        fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME, dir_fd=fd)
        fds.append(fd)
        parents.append(identity(os.fstat(fd)))
    leaf = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME, dir_fd=fd)
    fds.append(leaf)
    before = identity(os.fstat(leaf))
    assert stat.S_ISREG(before["st_mode"]) and stat.S_IMODE(before["st_mode"]) == 0o600
    assert before["st_size"] == expected_bytes and before["st_nlink"] == 1
    data = b""
    while len(data) <= expected_bytes:
        chunk = os.read(leaf, expected_bytes + 1 - len(data))
        if not chunk:
            break
        data += chunk
    assert len(data) == expected_bytes
    assert hashlib.sha256(data).hexdigest() == expected_sha
    text = data.decode("utf-8")
    assert identity(os.fstat(leaf)) == before
    assert identity(os.stat(parts[-1], dir_fd=fds[-2], follow_symlinks=False)) == before
    for parent_fd, prior in zip(fds[:-1], parents):
        assert identity(os.fstat(parent_fd)) == prior
    result = {"status":"PASS_EXACT_PUBLIC_SOURCE_READ_ONLY", "path":path,
        "bytes":len(data), "sha256":expected_sha, "before":before, "after":identity(os.fstat(leaf)),
        "ancestorCount":len(parents), "ancestorIdentitiesUnchanged":True,
        "noFollow":True, "noAtime":True, "sourceWrites":0, "compilerNativeAccountOperations":0,
        "seconds":time.monotonic()-started, "sourceZlibBase64":base64.b64encode(zlib.compress(data, 9)).decode("ascii")}
    print(json.dumps(result, ensure_ascii=False, separators=(",",":")))
finally:
    for fd in reversed(fds):
        os.close(fd)
