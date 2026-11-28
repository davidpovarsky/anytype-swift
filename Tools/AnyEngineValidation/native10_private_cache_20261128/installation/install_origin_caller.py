import os,sys,stat,json,hashlib,base64,time,signal
from pathlib import Path
ROOT=Path("/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1")
WANTED={"plain_cache_origin_pipe.py":(16777,"e6938b1ce2eff9359348dcfebab272520b376c2ea7123d9db41d33c29309efcf"),"qualify_plain_cache_origin_v2.py":(15597,"7255a947c162274f9bd730fd5b5b672eeff90bcd09d6144caa419dbd633083a6")}
FLAGS=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
def need(x,m):
    if not x:raise RuntimeError(m)
def ident(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def stop(s,f):raise TimeoutError("bounded fixed control extension")
signal.signal(signal.SIGALRM,stop);signal.setitimer(signal.ITIMER_REAL,10)
started=time.monotonic();os.umask(0o077)
need(os.geteuid()==0 and os.uname().nodename=="torah-social" and len(sys.argv)==3,"fixed host and two data arguments")
need(len(sys.argv[1])<8192 and len(sys.argv[2])<65536,"bounded data")
prior=json.loads(sys.argv[1]);rows=json.loads(sys.argv[2]);need(prior["status"]=="PASS_EXACT_TWO_PUBLIC_CONTROLS_INSTALLED_NOT_EXECUTED" and prior["root"]==str(ROOT),"actual initial installation")
need(ROOT.resolve(strict=True)==ROOT,"physical exact owner")
dfd=os.open(ROOT,FLAGS|os.O_DIRECTORY)
def read(name,expected=None):
    fd=os.open(name,FLAGS,dir_fd=dfd)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and st.st_uid==st.st_gid==0 and stat.S_IMODE(st.st_mode)==0o600 and st.st_nlink==1 and st.st_size<=65536,"closed private source shape")
        buf=bytearray()
        while len(buf)<=st.st_size:
            p=os.read(fd,min(65536,st.st_size+1-len(buf)))
            if not p:break
            buf.extend(p)
        need(len(buf)==st.st_size and ident(st)==ident(os.fstat(fd))==ident(os.stat(name,dir_fd=dfd,follow_symlinks=False)),"whole stable exact source")
        rec={"path":str(ROOT/name),"bytes":len(buf),"sha256":hashlib.sha256(buf).hexdigest(),"identity":ident(st)}
        if expected is not None:need(rec==expected,"preserve whole original bytes and all ten fields")
        return bytes(buf),rec
    finally:os.close(fd)
try:
    need(ident(os.fstat(dfd))[:5]==prior["directoryIdentity"][:5],"same Root-owned preparation")
    old={Path(r["path"]).name:r for r in prior["files"]};need(set(old)=={"plain_cache_origin.py","cache-atime-observation.json"},"exact prior files")
    with os.scandir(dfd) as it:
        before=[]
        for ent in it:
            need(len(before)<2,"two bounded original members");before.append(ent.name)
    need(set(before)==set(old),"no unadmitted existing source")
    for name,r in old.items():read(name,r)
    need(type(rows)is list and len(rows)==2,"two new files")
    bodies={}
    for row in rows:
        need(set(row)=={"name","bytes","sha256","base64"} and row["name"] in WANTED and row["name"] not in bodies,"closed unique payload")
        b=base64.b64decode(row["base64"],validate=True);need((len(b),hashlib.sha256(b).hexdigest())==WANTED[row["name"]]==(row["bytes"],row["sha256"]),"exact future source pin")
        bodies[row["name"]]=b
    need(set(bodies)==set(WANTED),"complete payload")
    free=os.statvfs(ROOT);need(free.f_bavail*free.f_frsize>512*1024**2+8*1024**2,"fixed development floor and small reservation")
    records=[]
    for name in sorted(bodies):
        fd=os.open(name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=dfd)
        try:
            os.fchown(fd,0,0);os.fchmod(fd,0o600);view=memoryview(bodies[name])
            while view:
                n=os.write(fd,view);need(n>0,"writeprogress");view=view[n:]
            os.fsync(fd)
        finally:os.close(fd)
        body,rec=read(name);need(body==bodies[name],"complete new file readback");records.append(rec)
    os.fsync(dfd)
    for name,r in old.items():read(name,r)
    with os.scandir(dfd) as it:
        names=[]
        for ent in it:
            need(len(names)<4,"bounded four control files");names.append(ent.name)
    need(set(names)==set(old)|set(WANTED),"exact complete new source closure")
    out={"schema":"pinkha-native10-origin-caller-source-installation-v1","status":"PASS_EXACT_ORIGIN_CALLER_CONTROLS_INSTALLED_NOT_EXECUTED","root":str(ROOT),"directoryIdentity":ident(os.fstat(dfd)),"preservedFiles":list(old.values()),"newFiles":records,"allOriginalTenFieldsAndBytesUnchanged":True,"sourceExecuted":False,"cachePayloadBytesRead":0,"utc":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"seconds":time.monotonic()-started}
finally:os.close(dfd)
signal.setitimer(signal.ITIMER_REAL,0);sys.stdout.write(json.dumps(out,sort_keys=True,separators=(",",":")));sys.stdout.flush()
