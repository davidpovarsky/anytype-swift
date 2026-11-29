import sys
sys.dont_write_bytecode=True
import os,stat,json,base64,gzip,hashlib,time,resource,signal
SPECS=json.loads("[{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/result.json\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":118740,\"sha256\":\"02af8344543615a00a7b1750a615767f648b5f75c98c2522b655e820fbc1c079\",\"cap\":118740},{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/terminal-candidate.json\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":1148,\"sha256\":\"7c62a2d1a8d5b7d9e003639226c83c79483aab81b9c442c8c8a73854dc8748d0\",\"cap\":1148},{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/commands/go-list-tests/original.log\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":58121,\"sha256\":\"48064f22d677e50f0155cc1046681956268de043532642a3059f822f073ea477\",\"cap\":58121},{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/commands/go-list-dependency/original.log\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":8405,\"sha256\":\"8684846ffada9b1fe3622bd1d8432ab8cf5cdf6d107b062b3adad985e474c648\",\"cap\":8405},{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/module-cache-view-tests-receipt.json\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":4916,\"sha256\":\"9ebbab22f2406e8ada9dfc5ec9fa21da2d63840eebf29f1f0e50c533f2b87fdb\",\"cap\":4916},{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/module-cache-view-dependency-receipt.json\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":null,\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"bytes\":4863,\"sha256\":\"9669d96264d4d8f376120956bdcbd6556e760122646d8d1d4ef3fa61edbc7b10\",\"cap\":4863}]")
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
        need(meta(os.fstat(leaf))==before,"source before/open equality")
        data=b""
        while True:
            check()
            chunk=os.read(leaf,min(65536,size-len(data)+1))
            if not chunk: break
            data+=chunk;R["payloadBytesRead"]+=len(chunk)
            need(len(data)<=size and R["payloadBytesRead"]<=524288,"aggregate/source grew")
        need(len(data)==size,"short source")
        need(meta(os.fstat(leaf))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source full11 after")
        data.decode("utf-8",errors="strict")
        sha=hashlib.sha256(data).hexdigest()
        if spec["sha256"] is not None: need(sha==spec["sha256"],"expected source hash")
        for i,(d,m) in enumerate(ancestors):
            check();current=meta(os.fstat(fds[i]))
            need(current[:5]==m[:5],"ancestor owner changed")
            if i>0:
                named=meta(os.stat(d.rsplit("/",1)[1],dir_fd=fds[i-1],follow_symlinks=False))
                need(named==current,"ancestor descriptor/path equality")
            if d==spec["root"]: need(current==m,"source root full metadata changed")
        need(meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"source final full11")
        R["rows"].append({"path":path,"sourceBytes":len(data),"sourceSHA256":sha,"sourceGitBlob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest(),"sourceUTF8":data.decode("utf-8",errors="strict"),"fullMetadata11":before,"ancestorRows":ancestors,"beforeOpenAfterFinalEqual":True,"expectedBytesAndHashEqual":spec["bytes"] is not None})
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
