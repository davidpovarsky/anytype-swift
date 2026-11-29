import sys
sys.dont_write_bytecode=True
import os,stat,json,base64,gzip,hashlib,time,resource,signal
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
START=time.monotonic()
def alarm(sig,frame): raise TimeoutError("ten-second read bound")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
def check():
    if time.monotonic()-START>=10: raise TimeoutError("ten-second read bound")
def meta(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def need(v,msg):
    if not v: raise RuntimeError(msg)
PATH="/mnt/development/toolchains/go1.27.4/go/src/cmd/go/internal/test/test.go"
ROOT="/mnt/development/toolchains/go1.27.4/go"
ROOT_OWNER=["2064","4718596","17917","1001","1002"]
R={"schema":"pinkha-exact-go-test-driver-source-read-v1","status":"FAIL","path":PATH,"started_ns":str(time.time_ns()),"payloadBytesRead":0,"children":0,"targetWrites":0,"ancestorRows":[],"cleanupErrors":[]}
fds=[]
success=False
try:
    need(os.uname().nodename=="torah-social" and os.geteuid()==0,"fixed Oracle NOATIME owner")
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
    fd=os.open("/",flags);fds.append(fd)
    R["ancestorRows"].append(["/",meta(os.fstat(fd))])
    built=""
    for name in PATH.split("/")[1:-1]:
        check(); before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
        need(stat.S_ISDIR(int(before[2])),"directory required")
        nxt=os.open(name,flags,dir_fd=fd);fds.append(nxt)
        need(meta(os.fstat(nxt))==before,"directory before/open equality")
        built+="/"+name
        R["ancestorRows"].append([built,before])
        if built==ROOT: need(before[:5]==ROOT_OWNER,"fixed Go root owner")
        fd=nxt
    name=PATH.rsplit("/",1)[1]
    before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
    need(stat.S_ISREG(int(before[2])) and before[5]=="1" and before[0]=="2064","regular single-link source")
    need(before[3:5]==["1001","1002"],"toolchain source ownership")
    size=int(before[6]);need(0<size<=262144,"source256KiB bound")
    leaf=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(leaf)
    need(meta(os.fstat(leaf))==before,"source before/open equality")
    data=b""
    while True:
        check()
        chunk=os.read(leaf,min(65536,size-len(data)+1))
        if not chunk: break
        data+=chunk;R["payloadBytesRead"]+=len(chunk)
        need(len(data)<=size,"source grew")
    need(len(data)==size,"short source")
    need(meta(os.fstat(leaf))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source full11 after")
    data.decode("utf-8",errors="strict")
    for i,(path,m) in enumerate(R["ancestorRows"]):
        check()
        current=meta(os.fstat(fds[i]))
        need(current[:5]==m[:5],"ancestor owner changed")
        if i>0:
            named=meta(os.stat(path.rsplit("/",1)[1],dir_fd=fds[i-1],follow_symlinks=False))
            need(named==current,"ancestor descriptor/path equality")
        if path==ROOT: need(current==m,"source root metadata changed")
    need(meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source final full11")
    R.update({"sourceBytes":len(data),"sourceSHA256":hashlib.sha256(data).hexdigest(),"sourceGitBlob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),"sourceBase64":base64.b64encode(data).decode(),"fullMetadata11":before,"beforeOpenAfterFinalEqual":True,"status":"SOURCE_CAPTURED_NOT_TOOL_POLICY_ACCEPTANCE"})
    success=True
except BaseException as exc:
    R["error"]=type(exc).__name__+": "+str(exc)[:600]
finally:
    for fd in reversed(fds):
        try: os.close(fd)
        except BaseException as exc: R["cleanupErrors"].append(str(exc)[:100])
R["allOwnedDescriptorsClosed"]=not R["cleanupErrors"]
if R["cleanupErrors"]: success=False;R["status"]="FAIL"
R["seconds"]=time.monotonic()-START
raw=json.dumps(R,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()
z=gzip.compress(raw,compresslevel=9,mtime=0)
frame=json.dumps({"schema":"pinkha-exact-source-gzip-frame-v1","rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),"gzipBytes":len(z),"body":base64.b64encode(z).decode()},sort_keys=True,separators=(",",":")).encode()+b"\n"
need(len(raw)<=524288 and len(frame)<=102400,"complete output bound")
check();sys.stdout.buffer.write(frame);sys.stdout.buffer.flush();check()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if success else 1)
