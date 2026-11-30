import os, stat, json, hashlib, resource, signal, time
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(5,5))
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
signal.alarm(15)
ROOT="/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source"
ROWS=[{"path":".runtime-artifacts/sdk-source/internal/spaceimpl/query.go","bytes":29095,"sha256":"c00bc0341f41f99f4bb6ae548c135676ef994c1ba342af76b7022547a4fbecc0","mode":384},{"path":".runtime-artifacts/sdk-source/space/query.go","bytes":6774,"sha256":"141d6f38254f231ea07cdc0135c7bacf8a38fbf8e6b6deeb8d4b896a1a1dd6d5","mode":384},{"path":".runtime-artifacts/sdk-source/internal/types/modules.go","bytes":4344,"sha256":"4042e01d4419b52a1b6e562c681dcc4eea796d26bee81336b1c9a52f78c727b6","mode":384},{"path":".runtime-artifacts/sdk-source/internal/types/registry.go","bytes":2302,"sha256":"32cc007149b03f3552e09288d27029ec1a4e1905a95e50f5a84a0bc394140e5b","mode":384},{"path":".runtime-artifacts/sdk-source/internal/schema/dataset.go","bytes":17370,"sha256":"b465bd938ed06a556ccd50d039fc59626d21c1291e4681781be03a8d791e8f1b","mode":384}]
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
assert len(ROWS)==5 and sum(row["bytes"] for row in ROWS)==59885
out=[]
try:
    for row in ROWS: out.append(read(row))
    result={"schema":"pinkha-e-structural-query-module-source-observer-v1","status":"PASS_PINNED_PUBLIC_SOURCE_READ_ONLY","files":out,"payloadBytes":sum(row["bytes"] for row in ROWS),"O_NOATIME":True,"O_NOFOLLOWEveryComponent":True,"directoryEnumerations":0,"compilerInvocations":0,"nativeInvocations":0,"children":0,"projectWrites":0}
except BaseException as exc:
    result={"schema":"pinkha-e-structural-query-module-source-observer-v1","status":"FAIL_PUBLIC_SOURCE_READ_ONLY","files":out,"error":type(exc).__name__+": "+str(exc),"compilerInvocations":0,"nativeInvocations":0,"children":0,"projectWrites":0}
print(json.dumps(result,ensure_ascii=False,separators=(",",":")))
if result["status"]!="PASS_PINNED_PUBLIC_SOURCE_READ_ONLY": raise SystemExit(1)
