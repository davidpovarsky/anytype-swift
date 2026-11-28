import os,sys,stat,json,hashlib,time,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(15,15))
resource.setrlimit(resource.RLIMIT_AS,(268435456,268435456))
EXPECTED=[{"path":"heart/core/files/image.go","bytes":7569,"sha256":"3e3b826a08aed82ec24b68c3095287efc70d756e65b183ef37e407af2520509d"},{"path":"heart/core/files/images.go","bytes":5151,"sha256":"c9263315ca035560f08bbeb2f44661fb1f292c7760799ae415ca7b8a0e568073"},{"path":"heart/pkg/lib/mill/schema/mill.go","bytes":1703,"sha256":"8dae4c07eab90601cc32f4ca8e782232722d80c4dfb2feb2d0ac8c7def99abe6"},{"path":"heart/pkg/lib/mill/schema/schema.go","bytes":754,"sha256":"a605833158a318c654eac2f77e8c54be84b5a980e20bfb31d5aa91dc0b4f4288"},{"path":"heart/pkg/lib/mill/image_resize.go","bytes":10106,"sha256":"5e8d185eeb4ffd1815faf32a572dc42d73b3b24b0e109b94287a825c08af47b2"},{"path":"heart/pkg/lib/mill/image_exif.go","bytes":3285,"sha256":"dcefbb088fee956fc8f8eaedb8f525f18f817fb22ee9ead0eee8c7767ac88b96"},{"path":"heart/core/block/simple/file/file.go","bytes":6536,"sha256":"e9557f10837a7609415eca4bef379b701fe1759f7e1f0e4de93182df300f615d"},{"path":"heart/pkg/lib/pb/storage/protos/file.proto","bytes":1211,"sha256":"3b83f17395c41c6d0514b92e74a47ae3985e3406ca3f04b6025be89acd01a56d"}]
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
        return {"path":row["path"],"physicalPath":path,"bytes":len(raw),"sha256":row["sha256"],"identity":identity(before),"identityUnchanged":True,"text":raw.decode("utf-8","strict")}
    finally:
        for fd in reversed(held):os.close(fd)
started=time.monotonic()
result={"schema":"pinkha-c-exact-image-witness-source-read-v1","status":"RUNNING","manifestSHA256":MANIFEST,"sourceRoot":ROOT,"members":[],"children":0,"directoryEnumeration":0,"compilerInvocations":0,"nativeInvocations":0,"sourceOrCacheWrites":0,"privatePayloadReads":0,"O_NOATIME":True,"O_NOFOLLOWEveryComponent":True}
exit_code=0
try:
    if len(EXPECTED)!=8 or sum(x["bytes"] for x in EXPECTED)!=36315:raise RuntimeError("fixed inventory")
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
