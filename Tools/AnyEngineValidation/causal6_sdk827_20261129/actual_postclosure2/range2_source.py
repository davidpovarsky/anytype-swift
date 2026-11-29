import sys
sys.dont_write_bytecode=True
import os,stat,json,base64,gzip,hashlib,time,resource,signal
SPECS=json.loads("[{\"path\":\"/var/lib/pinkha-w1-causal6-component-20261129-attempt2-postclosure2/receipt.json\",\"root\":\"/var/lib/pinkha-w1-causal6-component-20261129-attempt2-postclosure2\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":641591,\"sha256\":\"aadb64c5f83e2492cccb3dc9bf99fc2fee1d07fd1edc878e137a7aa8eece32f6\",\"cap\":641591,\"metadata11\":[\"2049\",\"2905398\",\"33152\",\"0\",\"0\",\"1\",\"641591\",\"1256\",\"1795955124058938367\",\"1795955124058938367\",\"1795955124058938367\"],\"offset\":524288,\"count\":117303},{\"path\":\"/var/lib/pinkha-w1-causal6-component-20261129-attempt2-postclosure2/terminal-candidate.json\",\"root\":\"/var/lib/pinkha-w1-causal6-component-20261129-attempt2-postclosure2\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":3284,\"sha256\":\"9e2a34c0a8f43e5b3fe0f060e60508ef9648d98c999790a82ea678fb9e9dcde9\",\"cap\":3284,\"metadata11\":[\"2049\",\"2905399\",\"33152\",\"0\",\"0\",\"1\",\"3284\",\"8\",\"1795955124409940435\",\"1795955124409940435\",\"1795955124409940435\"],\"offset\":0,\"count\":3284}]")
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(3,4))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
START=time.monotonic()
def alarm(sig,frame): raise TimeoutError("ten-second fixed read bound")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
def check():
    if time.monotonic()-START>=10: raise TimeoutError("ten-second fixed read bound")
def meta(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def need(v,msg):
    if not v: raise RuntimeError(msg)
R={"schema":"pinkha-fixed-go-action-sources-read-v1","status":"FAIL","started_ns":str(time.time_ns()),"payloadBytesRead":0,"children":0,"targetWrites":0,"rows":[],"cleanupErrors":[]}
fds=[]
success=False
try:
    need(os.uname().nodename=="torah-social" and os.geteuid()==0,"fixed Oracle NOATIME owner")
    for spec in SPECS:
        path=spec["path"]
        R["phaseOrPath"]=path
        flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
        fd=os.open("/",flags);fds.append(fd)
        ancestors=[["/",meta(os.fstat(fd))]]
        built=""
        for name in path.split("/")[1:-1]:
            check(); before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
            need(stat.S_ISDIR(int(before[2])),"directory required")
            nxt=os.open(name,flags,dir_fd=fd);fds.append(nxt)
            need(meta(os.fstat(nxt))==before,"directory before/open equality")
            built+="/"+name
            ancestors.append([built,before])
            if built==spec["root"] and spec["rootOwner"] is not None:
                need(before[:5]==spec["rootOwner"],"fixed source root owner")
            fd=nxt
        name=path.rsplit("/",1)[1]
        before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
        need(stat.S_ISREG(int(before[2])) and before[5]=="1","regular single-link source")
        if spec["fileDevice"] is not None: need(before[0]==spec["fileDevice"],"source device")
        if spec["fileOwner"] is not None: need(before[3:5]==spec["fileOwner"],"source ownership")
        if "expectedPermissions" in spec: need(stat.S_IMODE(int(before[2]))==spec["expectedPermissions"],"expected source permissions")
        size=int(before[6]);need(0<size<=spec["cap"],"individual fixed source bound")
        if spec["bytes"] is not None: need(size==spec["bytes"],"expected source bytes")
        leaf=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(leaf)
        need(meta(os.fstat(leaf))==before and before==spec["metadata11"],"source before/open exact original full11")
        offset,count=spec["offset"],spec["count"]
        need(type(offset) is int and type(count) is int and 0<=offset and 0<count<=262144 and offset+count<=size,"exact finite original-output range")
        need(os.lseek(leaf,offset,os.SEEK_SET)==offset,"exact range seek")
        data=b""
        while len(data)<count:
            check()
            chunk=os.read(leaf,min(65536,count-len(data)))
            need(bool(chunk),"short exact original-output range")
            data+=chunk;R["payloadBytesRead"]+=len(chunk)
            need(len(data)<=count and R["payloadBytesRead"]<=524288,"aggregate/range grew")
        need(len(data)==count,"short range")
        need(meta(os.fstat(leaf))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source full11 after")
        sha=hashlib.sha256(data).hexdigest()
        # Per-range integrity; whole expected source hash is mandatory in Root reassembly.
        for i,(d,m) in enumerate(ancestors):
            check();current=meta(os.fstat(fds[i]))
            need(current[:5]==m[:5],"ancestor owner changed")
            if i>0:
                named=meta(os.stat(d.rsplit("/",1)[1],dir_fd=fds[i-1],follow_symlinks=False))
                need(named==current,"ancestor descriptor/path equality")
            if d==spec["root"]: need(current==m,"source root full metadata changed")
        need(meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source final full11")
        R["rows"].append({"path":path,"sourceBytes":size,"sourceExpectedSHA256":spec["sha256"],"offset":offset,"rangeBytes":len(data),"rangeSHA256":sha,"rangeBase64":base64.b64encode(data).decode("ascii"),"fullMetadata11":before,"ancestorRows":ancestors,"beforeOpenAfterFinalEqual":True,"expectedSourceBytesEqual":spec["bytes"] is not None,"wholeSourceHashQualificationPendingRootReassembly":True})
        while fds:
            closing=fds.pop()
            try: os.close(closing)
            except BaseException as exc:
                R["cleanupErrors"].append(str(exc)[:100]);raise
    R["status"]="FIXED_SOURCES_CAPTURED_NOT_RUNTIME_ACCEPTANCE"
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
need(len(raw)<=1048576 and len(frame)<=102400,"complete output bound")
check();sys.stdout.buffer.write(frame);sys.stdout.buffer.flush();check()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if success else 1)
