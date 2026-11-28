import os,sys,stat,json,hashlib,base64,time
from pathlib import Path
root=Path("/mnt/development/projects/evidence/pinkha-w1-plain-cache-origin-v2-20261128-attempt2")
began=time.monotonic()
def need(ok,msg):
    if not ok:raise RuntimeError(msg)
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def tick():need(time.monotonic()-began<15,"finite original evidence read")
need(os.geteuid()==0 and os.uname().nodename=="torah-social","fixed Oracle")
current=Path("/")
for part in root.parts[1:]:
    current=current/part
    need(stat.S_ISDIR(current.lstat().st_mode),"physical root parents")
need(root.resolve(strict=True)==root,"physical exact evidence root")
need(identity(root.lstat())[0]==2064 and identity(root.lstat())[2:5]==[16832,0,0],"private original evidence directory")
specs=[("result.json",32768),("command/started.json",32768),("command/result.json",32768),("command/original.log",65536),("command/child-result.json",32768),("command/origin-stdout.json",32768),("command/origin-stderr.log",8192)]
rows=[]
for name,cap in specs:
    tick();p=root/name
    need(p.parent.resolve(strict=True)==p.parent and stat.S_ISDIR(p.parent.lstat().st_mode),"physical declared parent")
    try: fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
    except FileNotFoundError:
        rows.append({"path":str(p),"missing":True});continue
    try:
        s=os.fstat(fd);before=identity(s)
        need(stat.S_ISREG(s.st_mode) and s.st_dev==2064 and stat.S_IMODE(s.st_mode)==0o600 and s.st_uid==s.st_gid==0 and s.st_nlink==1 and 0<=s.st_size<=cap,"bounded single original file")
        parts=[];n=0
        while n<=cap:
            tick();b=os.read(fd,min(65536,cap+1-n))
            if not b:break
            n+=len(b);parts.append(b)
        raw=b"".join(parts)
        need(n==s.st_size and identity(os.fstat(fd))==before==identity(p.lstat()),"whole original unchanged evidence")
        if name=="result.json":need(n==9510 and hashlib.sha256(raw).hexdigest()=="56ed95e0d26e5485c159ed22d6b92b497783f1d5422ebe9b64b061395268e0b6","original tool terminal pin")
        rows.append({"path":str(p),"bytes":n,"sha256":hashlib.sha256(raw).hexdigest(),"identity":before,"base64":base64.b64encode(raw).decode("ascii"),"metadataUnchanged":True})
    finally:os.close(fd)
need(sum(r.get("bytes",0) for r in rows)<=262144,"whole fixed evidence cap")
print(json.dumps({"schema":"pinkha-root-original-origin-v3-evidence-read-v1","status":"READ_ONLY_ORIGINAL_SUCCESS_OUTPUTS_NOT_YET_ROOT_QUALIFIED","root":str(root),"files":rows,"seconds":time.monotonic()-began,"cachePayloadReads":0,"sourceWrites":0},sort_keys=True,separators=(",",":")))
