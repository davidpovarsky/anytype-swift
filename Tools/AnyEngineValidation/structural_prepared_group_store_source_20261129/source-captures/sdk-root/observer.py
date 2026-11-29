import os,sys,json,base64,hashlib,stat,time,resource,traceback
P=json.loads(base64.b64decode("eyJzY2hlbWEiOiJwaW5raGEtb25lLWZpeGVkLXNkay1vd25lci1yZWFkLXYxIiwicm9vdCI6Ii92YXIvbGliL3BpbmtoYS13MS1zdHJ1Y3R1cmFsLXJlcGxheTc4Ny0yMDI2MTEyOS1tZXRhZGF0YTEvY2FuZGlkYXRlIiwibWFwIjp7ImdpdEJsb2IiOiJhYjliZTVmZmZhYzIzOWUwYTAwN2EwNjhhN2M3MzdlM2Y3MmFlNDQ1IiwiYnl0ZXMiOjE1NTA4Niwic2hhMjU2IjoiOTcwNmZhNDQ4Nzk1YzMxM2RkMjkwYzIwMzc2ZTQzYzk5NjQwMDZkNWRlZTdiMDkxMjNkZDVmM2UxOWYyODEyNiJ9LCJvd25lcnMiOnsiL3Zhci9saWIiOlsiMjA0OSIsIjgzNjU3IiwiMTY4NzciLCIwIiwiMCJdLCIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1yZXBsYXk3ODctMjAyNjExMjktbWV0YWRhdGExIjpbIjIwNDkiLCIyODk0MzQyIiwiMTY4MzIiLCIwIiwiMCJdLCIvdmFyL2xpYi9waW5raGEtdzEtc3RydWN0dXJhbC1yZXBsYXk3ODctMjAyNjExMjktbWV0YWRhdGExL2NhbmRpZGF0ZSI6WyIyMDQ5IiwiMjg5NDM0NSIsIjE2ODMyIiwiMCIsIjAiXX0sImZpbGVzIjpbeyJwYXRoIjoic2RrLmdvIiwiYnl0ZXMiOjY5MjQ4LCJzaGEyNTYiOiI2NmI3NDE0ZDczNzE2OTdjY2EwODY3ZjI5ZTEzZGVkOWFmZTc4MWExNTcxYzJiOGM3NWZkNTI2OWQ0ZjIwMDk3In1dLCJ0b3RhbEJ5dGVzIjo2OTI0OCwib25lRmlsZUJ5dGVzIjo5ODMwNCwiZGVhZGxpbmVTZWNvbmRzIjoxMCwib3V0cHV0Qnl0ZXMiOjExNDY4OH0="))
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
start=time.monotonic()
result={"schema":"pinkha-fixed-source-read-observation-v1","started_ns":str(time.time_ns()),"status":"RUNNING","packet":P,"rows":[],"ancestors":[],"payload_bytes_read":0,"filesystem_writes":0,"children":0}
dirs={}
fds=[]
def check():
    if time.monotonic()-start>P["deadlineSeconds"]: raise RuntimeError("deadline")
def meta(s):
    return [str(s.st_dev),str(s.st_ino),str(s.st_mode),str(s.st_uid),str(s.st_gid),str(s.st_nlink),str(s.st_size),str(s.st_blocks),str(s.st_atime_ns),str(s.st_mtime_ns),str(s.st_ctime_ns)]
def directory(path):
    check()
    if path in dirs: return dirs[path][0]
    if path=="/":
        before=meta(os.lstat(path))
        fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
    else:
        parent,name=os.path.split(path)
        parentfd=directory(parent)
        before=meta(os.stat(name,dir_fd=parentfd,follow_symlinks=False))
        fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parentfd)
    fds.append(fd)
    current=meta(os.fstat(fd))
    if current!=before or not stat.S_ISDIR(int(current[2])): raise RuntimeError("directory identity")
    if path in P["owners"] and current[:5]!=P["owners"][path]: raise RuntimeError("retained ancestor owner")
    dirs[path]=(fd,before)
    return fd
def free(path):
    s=os.statvfs(path)
    return s.f_bavail*s.f_frsize
exitcode=0
try:
    if len(P["files"])!=1 or sum(x["bytes"] for x in P["files"])!=P["totalBytes"]: raise RuntimeError("fixed manifest")
    directory(P["root"])
    for item in P["files"]:
        check()
        relative=item["path"]
        if relative.startswith("/") or ".." in relative.split("/") or item["bytes"]>P["oneFileBytes"]: raise RuntimeError("fixed path")
        parent,name=os.path.split(P["root"]+"/"+relative)
        parentfd=directory(parent)
        before=meta(os.stat(name,dir_fd=parentfd,follow_symlinks=False))
        if not stat.S_ISREG(int(before[2])) or int(before[2])!=stat.S_IFREG|0o600 or before[3:6]!=["0","0","1"] or int(before[6])!=item["bytes"]: raise RuntimeError("file metadata admission")
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parentfd)
        try:
            opened=meta(os.fstat(fd))
            if opened!=before: raise RuntimeError("open identity")
            parts=[];remaining=item["bytes"]+1
            while remaining:
                check()
                block=os.read(fd,min(16384,remaining))
                if not block: break
                parts.append(block);remaining-=len(block)
            body=b"".join(parts)
            result["payload_bytes_read"]+=len(body)
            after=meta(os.fstat(fd))
        finally:
            os.close(fd)
        final=meta(os.stat(name,dir_fd=parentfd,follow_symlinks=False))
        if len(body)!=item["bytes"] or hashlib.sha256(body).hexdigest()!=item["sha256"] or before!=opened or before!=after or before!=final: raise RuntimeError("complete bytes or identity")
        body.decode("utf-8","strict")
        result["rows"].append({"path":relative,"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest(),"base64":base64.b64encode(body).decode(),"before":before,"opened":opened,"after":after,"final":final,"fd_closed":True})
    for path,(fd,before) in dirs.items():
        check()
        after=meta(os.fstat(fd));final=meta(os.lstat(path))
        if before!=after or before!=final: raise RuntimeError("ancestor final identity")
        result["ancestors"].append({"path":path,"before":before,"after":after,"final":final})
    if result["payload_bytes_read"]!=P["totalBytes"]: raise RuntimeError("total")
    result["status"]="PASS_EXACT_ONE_SDK_OWNER_SOURCE_READ_ONLY"
    result["root_free_bytes_observed"]=free("/")
    result["development_free_bytes_observed"]=free("/mnt/development")
except Exception as exc:
    exitcode=1
    result["status"]="FAIL_READ_ONLY_NO_RETRY"
    result["error_type"]=type(exc).__name__
    result["error"]=str(exc)
finally:
    for fd in reversed(fds): os.close(fd)
    result["all_directory_fds_closed"]=True
    result["finished_ns"]=str(time.time_ns())
    result["duration_seconds"]=time.monotonic()-start
    raw=json.dumps(result,separators=(",",":"),ensure_ascii=True)
    if len(raw.encode())>P["outputBytes"]: raise RuntimeError("output cap")
    sys.stdout.write(raw+"\n");sys.stdout.flush()
    check()
sys.exit(exitcode)
