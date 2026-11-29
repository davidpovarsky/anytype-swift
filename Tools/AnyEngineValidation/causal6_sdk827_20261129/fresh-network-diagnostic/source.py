import os,sys,json,ctypes,base64,hashlib,resource,signal,time,socket,struct,fcntl
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
start=time.monotonic()
def check():
    if time.monotonic()-start>=5: raise TimeoutError("five-second namespace observation")
def alarm(_n,_f): raise TimeoutError("five-second namespace observation")
signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,5)
def namespace_ids():
    out={}
    for name in ("net","mnt","user","pid","ipc","uts","cgroup"):
        check()
        fd=os.open("/proc/self/ns/"+name,os.O_RDONLY|os.O_CLOEXEC)
        try:
            st=os.fstat(fd);out[name]=[st.st_dev,st.st_ino]
        finally: os.close(fd)
    return out
def fixed_read(path):
    check()
    assert path in ("/proc/self/net/dev","/proc/self/net/route","/proc/self/net/ipv6_route","/proc/self/net/if_inet6")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    try:
        raw=bytearray()
        while True:
            check();part=os.read(fd,min(4096,8193-len(raw)))
            if not part: break
            assert len(raw)+len(part)<=8192
            raw.extend(part)
        return bytes(raw)
    finally: os.close(fd)
r={"schema":"pinkha-private-network-proc-observation-v1","status":"FAIL",
   "pid":os.getpid(),"node":os.uname().nodename,"machine":os.uname().machine,
   "kernel":os.uname().release,"targetWrites":0,"childrenStarted":0,
   "compilerInvocations":0,"testEvents":0,"socketTrafficSent":False,"originalRuntimeRouteBytesRecovered":False}
code=1
try:
    assert r["node"]=="torah-social" and r["machine"]=="aarch64" and os.getuid()==os.geteuid()==0
    r["beforeNamespaces"]=namespace_ids()
    libc=ctypes.CDLL(None,use_errno=True)
    libc.unshare.argtypes=[ctypes.c_int];libc.unshare.restype=ctypes.c_int
    result=libc.unshare(0x00020000|0x40000000)
    r["unshareResult"]=result;r["unshareErrno"]=ctypes.get_errno() if result else 0
    assert result==0
    r["afterNamespaces"]=namespace_ids()
    assert all(r["afterNamespaces"][k]!=r["beforeNamespaces"][k] for k in ("net","mnt"))
    assert all(r["afterNamespaces"][k]==r["beforeNamespaces"][k] for k in ("user","pid","ipc","uts","cgroup"))
    rows=[]
    for path in ("/proc/self/net/dev","/proc/self/net/route","/proc/self/net/ipv6_route","/proc/self/net/if_inet6"):
        raw=fixed_read(path)
        rows.append({"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
            "base64":base64.b64encode(raw).decode("ascii"),"ascii":raw.decode("ascii"),
            "splitlines":raw.decode("ascii").splitlines()})
    r["observations"]=rows
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as control:
        buf=bytearray(struct.pack("16sH22x",b"lo",0))
        assert len(buf)==40
        fcntl.ioctl(control.fileno(),0x8913,buf,True)
        flags=struct.unpack_from("H",buf,16)[0]
        r["loopbackFlags"]=flags
        r["loopbackFlagSet"]=bool(flags&8)
        r["loopbackUpFlagSet"]=bool(flags&1)
    r["finalNamespaces"]=namespace_ids()
    assert r["finalNamespaces"]==r["afterNamespaces"] and os.getpid()==r["pid"]
    r["status"]="OBSERVED_NEW_PRIVATE_NAMESPACE_METADATA_ONLY"
    r["seconds"]=time.monotonic()-start
    check();code=0
except BaseException as e:
    r["error"]=type(e).__name__+": "+str(e)[:1024]
wire=(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
assert len(wire)<=65536
check();sys.stdout.buffer.write(wire);sys.stdout.buffer.flush();check()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(code)
