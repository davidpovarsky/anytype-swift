import os,sys,stat,json,hashlib,base64,time,signal,resource
from pathlib import Path
ROOT=Path("/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1")
ALLOWED={"plain_cache_origin.py":(51644,"a899847c2a91c0a4b8a3b9f22dfabf65876ad986d8ed36f81097562eeecac711"),"cache-atime-observation.json":(1898,"05ed6145a9ecbfd9d022fa8c063290aa64f38c395bcb749ad6e5c8c9c46faeb3")}
started=time.monotonic()
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def stop(s,f):raise TimeoutError("finite exact two-file source installation")
signal.signal(signal.SIGALRM,stop);signal.setitimer(signal.ITIMER_REAL,10)
def need(ok,m):
    if not ok:raise RuntimeError(m)
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def space(path):s=os.statvfs(path);return s.f_bavail*s.f_frsize
def guard():
    need(time.monotonic()-started<10,"installation deadline")
    need(space("/")>2*1024**3+128*1024**2 and space("/mnt/development")>512*1024**2+8*1024**2,"fresh installation floor and reservation")
need(os.geteuid()==0 and os.uname().nodename=="torah-social","fixed authorized host")
need(len(sys.argv)==2,"one bounded installation data argument")
need(len(sys.argv[1])<100000,"bounded exact public payload")
rows=json.loads(sys.argv[1]);need(type(rows)is list and len(rows)==2,"exact two files")
data={}
for row in rows:
    need(set(row)=={"name","bytes","sha256","base64"} and row["name"] in ALLOWED and row["name"] not in data,"closed unique file")
    raw=base64.b64decode(row["base64"],validate=True)
    need((len(raw),hashlib.sha256(raw).hexdigest())==ALLOWED[row["name"]]==(row["bytes"],row["sha256"]),"whole exact input")
    data[row["name"]]=raw
need(set(data)==set(ALLOWED),"complete fixed files")
need(ROOT.parent.resolve(strict=True)==ROOT.parent and ROOT.parent.is_dir(),"existing physical parent")
need(not os.path.lexists(ROOT),"never replace an existing preparation")
guard();os.umask(0o077);os.mkdir(ROOT,0o700)
dfd=os.open(ROOT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
out={"schema":"pinkha-native10-first-two-controls-installation-v1","status":"FAIL","root":str(ROOT),"created":True,"files":[],"noSourceExecution":True,"cachePayloadBytesRead":0}
try:
    os.fchown(dfd,0,0);os.fchmod(dfd,0o700)
    need(os.fstat(dfd).st_dev==2064,"same development device")
    for name in sorted(data):
        guard();raw=data[name]
        fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=dfd)
        try:
            os.fchown(fd,0,0);os.fchmod(fd,0o600)
            view=memoryview(raw)
            while view:
                guard();n=os.write(fd,view);need(n>0,"positive bounded write");view=view[n:]
            os.fsync(fd)
        finally:os.close(fd)
        fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=dfd)
        try:
            st=os.fstat(fd);got=bytearray()
            while len(got)<=len(raw):
                part=os.read(fd,min(65536,len(raw)+1-len(got)))
                if not part:break
                got.extend(part)
            need(bytes(got)==raw and ident(st)==ident(os.fstat(fd))==ident(os.stat(name,dir_fd=dfd,follow_symlinks=False)),"complete stable retained source readback")
            need(stat.S_ISREG(st.st_mode) and stat.S_IMODE(st.st_mode)==0o600 and st.st_uid==st.st_gid==0 and st.st_nlink==1,"exact private file")
            out["files"].append({"path":str(ROOT/name),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"identity":ident(st)})
        finally:os.close(fd)
    os.fsync(dfd);guard()
    names=sorted(os.listdir(dfd));need(names==sorted(data),"only exact newly installed controls")
    out.update(status="PASS_EXACT_TWO_PUBLIC_CONTROLS_INSTALLED_NOT_EXECUTED",directoryIdentity=ident(os.fstat(dfd)),elapsedSeconds=time.monotonic()-started,utc=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()))
finally:os.close(dfd)
signal.setitimer(signal.ITIMER_REAL,0)
sys.stdout.write(json.dumps(out,sort_keys=True,separators=(",",":")));sys.stdout.flush()
