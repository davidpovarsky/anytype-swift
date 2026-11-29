import sys
sys.dont_write_bytecode=True
import base64,hashlib,json,os,resource,signal,stat,time
root="/mnt/development/projects/evidence/pinkha-w1-rpc-cancellation-swift-20261129-attempt1"
expected=["2064","1485192","17856","0","1002"]
start=time.monotonic();fds=[]
def need(x,m):
    if not x:raise RuntimeError(m)
def md(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def tick():need(time.monotonic()-start<5,"five second bound")
def alarm(n,f):raise RuntimeError("observer timeout")
def op(name,flags,p=None):
    tick();old=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
    try:
        fd=os.open(name,flags) if p is None else os.open(name,flags,dir_fd=p)
        fds.append(fd);return fd
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
def close(fd):
    old=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGALRM})
    try:
        if fd in fds:os.close(fd);fds.remove(fd)
    finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728));resource.setrlimit(resource.RLIMIT_CPU,(2,3));resource.setrlimit(resource.RLIMIT_NOFILE,(32,32));resource.setrlimit(resource.RLIMIT_FSIZE,(0,0));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,5)
flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
rows=[]
try:
    parent=op("/",flags|os.O_DIRECTORY)
    chain=[]
    for part in root.split("/")[1:]:
        before=md(os.stat(part,dir_fd=parent,follow_symlinks=False));need(stat.S_ISDIR(int(before[2])),"physical directory")
        child=op(part,flags|os.O_DIRECTORY,parent);need(md(os.fstat(child))==before==md(os.stat(part,dir_fd=parent,follow_symlinks=False)),"directory identity")
        chain.append({"pathPart":part,"metadata11":before})
        close(parent);parent=child
    anchor=md(os.fstat(parent));need(anchor[:5]==expected,"exact failed output")
    source=op("source",flags|os.O_DIRECTORY,parent)
    for relative,fd_parent,leaf in (("source/WithUncancellableHandler.swift",source,"WithUncancellableHandler.swift"),("result.json",parent,"result.json")):
        before=md(os.stat(leaf,dir_fd=fd_parent,follow_symlinks=False))
        need(stat.S_ISREG(int(before[2])) and before[3:6]==["0","1002","1"] and (int(before[2])&0o7777)==0o600 and 0<=int(before[6])<=32768,"exact failed-owned regular file")
        fd=op(leaf,flags,fd_parent);need(md(os.fstat(fd))==before,"open identity")
        raw=b""
        while len(raw)<int(before[6]):
            tick();part=os.read(fd,min(4096,int(before[6])-len(raw)));need(bool(part),"complete file");raw+=part
        need(os.read(fd,1)==b"" and md(os.fstat(fd))==before==md(os.stat(leaf,dir_fd=fd_parent,follow_symlinks=False)),"whole final file")
        rows.append({"path":root+"/"+relative,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"metadata11":before,"utf8":raw.decode("utf-8")});close(fd)
    need(md(os.fstat(parent))==anchor,"unchanged failed root")
    result={"schema":"pinkha-swift8-failed-owned-two-file-readback-v1","status":"READ_BACK_FAILURE_ONLY","root":root,"owner":anchor,"parentChain":chain,"files":rows,"children":0,"targetWrites":0,"testEvents":0,"payloadBytesRead":sum(r["bytes"] for r in rows)}
finally:
    for fd in list(reversed(fds)):close(fd)
result["allOwnedFDsClosed"]=not fds;result["seconds"]=time.monotonic()-start
wire=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode();need(len(wire)<=65536,"output cap")
sys.stdout.buffer.write(wire);sys.stdout.buffer.flush();tick();signal.setitimer(signal.ITIMER_REAL,0)
