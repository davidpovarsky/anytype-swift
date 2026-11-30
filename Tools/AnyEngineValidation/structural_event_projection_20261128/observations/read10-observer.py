import os, stat, json, hashlib, resource, signal, time
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(5,5))
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
signal.alarm(15)
ROOT="/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source"
ROWS=[{"path":".runtime-artifacts/sdk-source/internal/spaceobjects/native_part_policy.go","bytes":1447,"sha256":"c6f8bb9654a911ed5d70cc7ade01d9082d03e3d92e52dced5bbb9e28a73b121f","mode":384},{"path":".runtime-artifacts/sdk-source/internal/spaceobjects/native_definition_policy.go","bytes":3033,"sha256":"fb5e3b50d9ecd7286d1f91e590cd5da6446e2ae25d8363fca0b5143efed6af7c","mode":384}]
def identity(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)
def node(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid)
def read(row):
    path=ROOT+"/"+row["path"]
    parts=path.split("/")[1:]
    assert parts and all(p and p not in (".","..") for p in parts)
    descriptors=[]
    edges=[]
    try:
        parent=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
        descriptors.append(parent)
        for component in parts[:-1]:
            before=os.stat(component,dir_fd=parent,follow_symlinks=False)
            assert stat.S_ISDIR(before.st_mode)
            child=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parent)
            descriptors.append(child)
            assert node(os.fstat(child))==node(before)
            edges.append((parent,component,child,node(before)))
            parent=child
        name=parts[-1]
        before=os.stat(name,dir_fd=parent,follow_symlinks=False)
        assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
        assert before.st_size==row["bytes"] and stat.S_IMODE(before.st_mode)==row["mode"]
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parent)
        descriptors.append(fd)
        assert identity(os.fstat(fd))==identity(before)
        chunks=[]; total=0
        while total<=before.st_size:
            chunk=os.read(fd,min(65536,before.st_size+1-total))
            if not chunk: break
            chunks.append(chunk); total+=len(chunk)
        body=b"".join(chunks)
        assert len(body)==before.st_size and hashlib.sha256(body).hexdigest()==row["sha256"]
        assert identity(os.fstat(fd))==identity(before)
        assert identity(os.stat(name,dir_fd=parent,follow_symlinks=False))==identity(before)
        for owner,component,child,expected in edges:
            assert node(os.stat(component,dir_fd=owner,follow_symlinks=False))==expected
            assert node(os.fstat(child))==expected
        return dict(row,root=ROOT,identity=list(identity(before)),identityUnchanged=True,text=body.decode("utf-8"))
    finally:
        for fd in reversed(descriptors): os.close(fd)
assert len(ROWS)==2 and sum(row["bytes"] for row in ROWS)==4480
out=[]
try:
    for row in ROWS: out.append(read(row))
    result={"schema":"pinkha-e-structural-native-read-policy-source-observer-v1","status":"PASS_PINNED_PUBLIC_SOURCE_READ_ONLY","files":out,"payloadBytes":sum(row["bytes"] for row in ROWS),"O_NOATIME":True,"O_NOFOLLOWEveryComponent":True,"directoryEnumerations":0,"compilerInvocations":0,"nativeInvocations":0,"children":0,"projectWrites":0}
except BaseException as exc:
    result={"schema":"pinkha-e-structural-native-read-policy-source-observer-v1","status":"FAIL_PUBLIC_SOURCE_READ_ONLY","files":out,"error":type(exc).__name__+": "+str(exc),"compilerInvocations":0,"nativeInvocations":0,"children":0,"projectWrites":0}
print(json.dumps(result,ensure_ascii=False,separators=(",",":")))
if result["status"]!="PASS_PINNED_PUBLIC_SOURCE_READ_ONLY": raise SystemExit(1)
