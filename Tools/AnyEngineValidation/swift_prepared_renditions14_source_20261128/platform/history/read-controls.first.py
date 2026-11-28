import os, stat, hashlib, json, resource, time
resource.setrlimit(resource.RLIMIT_AS, (128 << 20, 128 << 20))
resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
items = json.loads("[{\"key\":\"package\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-current50-store6-c15-captured-image-component-20261128-prepared2/controls/Package.swift\",\"bytes\":1428,\"sha256\":\"155de6ef1f365917130afd6730d0a31a82febc62e38b77a43dec772e0df628a5\"},{\"key\":\"compilerObservations\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-current50-store6-c15-captured-image-component-20261128-prepared1/actual-current50-mac1/compiled-observations1/original-compiler-observations.json\",\"bytes\":17954,\"sha256\":\"cb8b0548635f2d22740a78f27ea0695328f7f84e75286d6ca1a4988a2a66cb8c\"},{\"key\":\"compilerLog\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-current50-store6-c15-captured-image-component-20261128-prepared1/actual-current50-mac1/commands/2-store6-partition-swift/original.log\",\"bytes\":277605,\"sha256\":\"be584ad63d7032e5eee83416de88657d74a14a2bac55f67ad6d1ec40b7c6b154\"},{\"key\":\"cryptoFileList\",\"path\":\"/mnt/development/projects/evidence/pinkha-w3-current50-store6-c15-captured-image-component-20261128-prepared1/actual-current50-mac1/compiled-observations1/originals/FileList/Crypto.SwiftFileList\",\"bytes\":11038,\"sha256\":\"c00d29a456a154cdfa28f6099943427fa9d0ba8fe06fbf8504747f3595337b2e80\"}]")
def identity(s):
    return {k:getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns")}
def read_exact(item):
    assert item["bytes"] <= 300000
    fds, parents = [], []
    try:
        fd = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME)
        fds.append(fd); parents.append(identity(os.fstat(fd)))
        parts = item["path"].strip("/").split("/")
        for part in parts[:-1]:
            fd = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME, dir_fd=fd)
            fds.append(fd); parents.append(identity(os.fstat(fd)))
        leaf = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NOATIME, dir_fd=fd)
        fds.append(leaf); before = identity(os.fstat(leaf))
        assert stat.S_ISREG(before["st_mode"]) and before["st_nlink"] == 1
        assert before["st_size"] == item["bytes"]
        data = b""
        while len(data) <= item["bytes"]:
            chunk = os.read(leaf, item["bytes"] + 1 - len(data))
            if not chunk: break
            data += chunk
        assert len(data) == item["bytes"] and hashlib.sha256(data).hexdigest() == item["sha256"]
        text = data.decode("utf-8")
        assert identity(os.fstat(leaf)) == before
        assert identity(os.stat(parts[-1], dir_fd=fds[-2], follow_symlinks=False)) == before
        for parent_fd, prior in zip(fds[:-1], parents):
            assert identity(os.fstat(parent_fd)) == prior
        row = dict(item, before=before, after=identity(os.fstat(leaf)), ancestorIdentitiesUnchanged=True, noFollow=True, noAtime=True)
        if item["key"] == "compilerLog":
            lines = text.splitlines(keepends=True)
            wanted = [394,539,958,962,1965]
            row["lineCount"] = len(lines)
            row["excerpts"] = [{"line":n,"text":lines[n-1]} for n in wanted]
        else:
            row["text"] = text
        return row
    finally:
        for fd in reversed(fds): os.close(fd)
started = time.monotonic()
rows = [read_exact(item) for item in items]
result = {"status":"PASS_FOUR_EXACT_PUBLIC_W3_MAC_SOURCE_CONTROLS_READ_ONLY", "inputs":rows,
    "fullInputBytes":sum(item["bytes"] for item in items), "projectWrites":0, "compilerNativeAccountOperations":0,
    "macOperations":0, "seconds":time.monotonic()-started, "provenance":"Root-authorized exact W3 HQ51 story1220969476338080"}
encoded = json.dumps(result, ensure_ascii=False, separators=(",",":"))
assert len(encoded.encode("utf-8")) <= 65 * 1024
print(encoded)
