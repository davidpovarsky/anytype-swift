import os,sys,stat,json,hashlib,time,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(15,15))
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
EXPECTED=[{"path":"heart/pkg/lib/bundle/relation.gen.go","bytes":109079,"sha256":"3a9d87d20a041b88b18137aa0feb4bc24a7f96703cbf6a016e84269c0c957500"}]
ROOT="/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt3/source"
MANIFEST="8ac407e75a4bfb42c359a2f72b3822c44990caedf2351d00d78315de5c96a04b"
required=["O_NOATIME","O_NOFOLLOW","O_CLOEXEC","O_DIRECTORY"]
if any(not hasattr(os,n) for n in required): raise RuntimeError("required open flags unavailable")
def identity(st):
    return {"device":st.st_dev,"inode":st.st_ino,"mode":st.st_mode,"links":st.st_nlink,"uid":st.st_uid,"gid":st.st_gid,"bytes":st.st_size,"atime_ns":str(st.st_atime_ns),"mtime_ns":str(st.st_mtime_ns),"ctime_ns":str(st.st_ctime_ns)}
def exact_read(row):
    path=ROOT+"/"+row["path"]
    if not path.startswith(ROOT+"/heart/") or "//" in path or "/../" in path: raise RuntimeError("fixed path")
    components=path.split("/")[1:]
    held=[]
    current=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME)
    held.append(current)
    directory_identities=[]
    try:
        for component in components[:-1]:
            parent=current
            named=os.stat(component,dir_fd=parent,follow_symlinks=False)
            nxt=os.open(component,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parent)
            held.append(nxt)
            opened=os.fstat(nxt)
            if not stat.S_ISDIR(opened.st_mode) or identity(named)!=identity(opened): raise RuntimeError("directory identity")
            directory_identities.append((parent,component,nxt,identity(opened)))
            current=nxt
        leaf=components[-1]
        named=os.stat(leaf,dir_fd=current,follow_symlinks=False)
        fd=os.open(leaf,os.O_RDONLY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=current)
        held.append(fd)
        before=os.fstat(fd)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size!=row["bytes"] or identity(named)!=identity(before): raise RuntimeError("file identity/size")
        chunks=[]
        left=row["bytes"]+1
        while left:
            chunk=os.read(fd,min(left,32768))
            if not chunk:break
            chunks.append(chunk);left-=len(chunk)
        raw=b"".join(chunks)
        if len(raw)!=row["bytes"] or hashlib.sha256(raw).hexdigest()!=row["sha256"]:raise RuntimeError("exact source hash/size")
        after=os.fstat(fd)
        if identity(after)!=identity(before) or identity(os.stat(leaf,dir_fd=current,follow_symlinks=False))!=identity(before):raise RuntimeError("changed file")
        for parent,component,opened_fd,expected in directory_identities:
            if identity(os.fstat(opened_fd))!=expected or identity(os.stat(component,dir_fd=parent,follow_symlinks=False))!=expected:raise RuntimeError("changed directory")
        decoded=raw.decode("utf-8","strict")
        symbols=["RelationKeyWidthInPixels","RelationKeyHeightInPixels","RelationKeyCamera","RelationKeyExposure","RelationKeyFocalRatio","RelationKeyCameraIso","RelationKeyMediaArtistName","RelationKeyMediaArtistURL","RelationKeyImageKind","RelationKeyIconImage"]
        selected=[{"line":i+1,"text":line} for i,line in enumerate(decoded.splitlines()) if any(symbol in line for symbol in symbols)]
        if len(selected)>100:raise RuntimeError("selected line bound")
        return {"path":row["path"],"physicalPath":path,"bytes":len(raw),"sha256":row["sha256"],"identity":identity(before),"identityUnchanged":True,"symbols":symbols,"selectedLines":selected,"projectionOnly":True}
    finally:
        for fd in reversed(held):os.close(fd)
started=time.monotonic()
result={"schema":"pinkha-c-exact-image-witness-source-read-v1","status":"RUNNING","manifestSHA256":MANIFEST,"sourceRoot":ROOT,"members":[],"children":0,"directoryEnumeration":0,"compilerInvocations":0,"nativeInvocations":0,"sourceOrCacheWrites":0,"privatePayloadReads":0,"O_NOATIME":True,"O_NOFOLLOWEveryComponent":True}
exit_code=0
try:
    if len(EXPECTED)!=1 or sum(x["bytes"] for x in EXPECTED)!=109079:raise RuntimeError("fixed inventory")
    for row in EXPECTED:result["members"].append(exact_read(row))
    result["sourceBytes"]=sum(x["bytes"] for x in result["members"])
    result["status"]="PASS_EXACT_PUBLIC_SOURCE_READ_ONLY"
except BaseException as exc:
    result["status"]="FAIL_RETAINED_SOURCE_READ"
    result["errorType"]=type(exc).__name__;result["error"]=str(exc)
    exit_code=1
result["seconds"]=time.monotonic()-started
output=json.dumps(result,ensure_ascii=False,separators=(",",":"))
if len(output.encode("utf-8"))>65000:
    result={key:value for key,value in result.items() if key!="members"}
    result["status"]="FAIL_OUTPUT_BOUND";result["error"]="Full source output exceeds65000 bytes; no acceptance."
    output=json.dumps(result,separators=(",",":"));exit_code=1
sys.stdout.write(output+"\n")
sys.exit(exit_code)
