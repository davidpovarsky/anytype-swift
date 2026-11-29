import sys
sys.dont_write_bytecode=True
import hashlib,json,os,resource,signal,stat,time
SPEC=json.loads("[{\"metadata11\":[\"2064\",\"11193\",\"33261\",\"1001\",\"1002\",\"1\",\"35095592\",\"68552\",\"1795916988276821067\",\"1795117971000000000\",\"1795391589572740514\"],\"path\":\"/mnt/development/tooling/swiftly/toolchains/6.4.3/usr/bin/swift-driver\"},{\"metadata11\":[\"2064\",\"11196\",\"33261\",\"1001\",\"1002\",\"1\",\"208647456\",\"407528\",\"1795916990799836515\",\"1795104844000000000\",\"1795391594707770575\"],\"path\":\"/mnt/development/tooling/swiftly/toolchains/6.4.3/usr/bin/swift-frontend\"},{\"metadata11\":[\"2064\",\"11144\",\"33261\",\"1001\",\"1002\",\"1\",\"166416784\",\"325048\",\"1795916994136856943\",\"1795103485000000000\",\"1795391585873718858\"],\"path\":\"/mnt/development/tooling/swiftly/toolchains/6.4.3/usr/bin/clang-21\"}]")
began=time.monotonic()
deadline=began+20
handles=[]
total=0
rows=[]
def need(x,m):
    if not x:raise RuntimeError(m)
def tick():
    need(time.monotonic()<deadline,"finite tool identity deadline")
def alarm(n,f):raise RuntimeError("tool identity alarm")
def meta(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def acquire(path,flags,parent=None):
    tick()
    old=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
    try:
        fd=os.open(path,flags) if parent is None else os.open(path,flags,dir_fd=parent)
        handles.append(fd)
        return fd
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
def close(fd):
    old=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
    try:
        if fd in handles:
            os.close(fd)
            handles.remove(fd)
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(5,6))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,20)
result={"schema":"pinkha-existing-swift-three-tool-byte-identity-v1","status":"FAIL","compilerInvocations":0,"children":0,"targetWrites":0,"dependencyClosureQualified":False}
try:
    need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.geteuid()==0,"fixed Oracle")
    need(len(SPEC)==3 and sum(int(r["metadata11"][6]) for r in SPEC)==410159832,"fixed tool set")
    for expected in SPEC:
        path=expected["path"]
        need(path.startswith("/mnt/development/tooling/swiftly/toolchains/6.4.3/usr/bin/") and os.path.normpath(path)==path,"fixed physical path")
        trace=[]
        fd=acquire("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
        trace.append((None,None,fd,meta(os.fstat(fd))))
        parts=path.split("/")[1:]
        for name in parts[:-1]:
            before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
            need(stat.S_ISDIR(int(before[2])),"physical parent")
            child=acquire(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,fd)
            need(meta(os.fstat(child))==before==meta(os.stat(name,dir_fd=fd,follow_symlinks=False)),"parent name identity")
            trace.append((fd,name,child,before));fd=child
        before=meta(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False))
        need(before==expected["metadata11"] and stat.S_ISREG(int(before[2])) and before[5]=="1","observed tool full11")
        leaf=acquire(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,fd)
        need(meta(os.fstat(leaf))==before,"tool opened identity")
        size=int(before[6]);got=0;sha=hashlib.sha256();header=b""
        while got<size:
            tick()
            requested=min(65536,size-got)
            need(total+requested<=410159832,"exact aggregate tool read budget")
            block=os.read(leaf,requested)
            need(0<len(block)<=requested,"complete tool")
            if len(header)<20:header+=(block[:20-len(header)])
            got+=len(block);total+=len(block);sha.update(block)
        need(os.read(leaf,1)==b"" and got==size,"exact tool EOF")
        need(meta(os.fstat(leaf))==before==meta(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)),"tool final identity")
        need(header[:4]==b"\x7fELF" and header[4:6]==bytes([2,1]) and int.from_bytes(header[18:20],"little")==183,"native AArch64 ELF")
        rows.append({"path":path,"bytes":size,"sha256":sha.hexdigest(),"metadata11":before,"wholeHashed":True,"beforeOpenAfterNameFull11Equal":True,"ELFClass":64,"ELFMachine":183})
        close(leaf)
        for parent,name,held,identity in reversed(trace):
            need(meta(os.fstat(held))==identity,"held tool namespace unchanged")
            if parent is not None:need(meta(os.stat(name,dir_fd=parent,follow_symlinks=False))==identity,"named tool namespace unchanged")
            close(held)
    need(total==410159832 and not handles,"complete tool bytes and descriptors")
    result.update(status="CURRENT_THREE_TOOL_IDENTITIES_OBSERVED_NOT_DEPENDENCY_CLOSURE",rows=rows,payloadBytesRead=total)
except BaseException as e:
    result.update(error={"type":type(e).__name__,"message":str(e)},rows=rows,payloadBytesRead=total)
finally:
    for fd in list(reversed(handles)):
        close(fd)
result["allOwnedFDsClosed"]=not handles
result["seconds"]=time.monotonic()-began
raw=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode()
need(len(raw)<=16384,"bounded complete result")
sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
tick()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if result["status"]=="CURRENT_THREE_TOOL_IDENTITIES_OBSERVED_NOT_DEPENDENCY_CLOSURE" else 1)
