import os,stat,json,hashlib,base64,resource,signal,time,datetime
resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
resource.setrlimit(resource.RLIMIT_CPU,(5,6))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def alarm(*a): raise TimeoutError("source lookup 10-second bound")
signal.signal(signal.SIGALRM,alarm); signal.alarm(10)
START=datetime.datetime.now(datetime.timezone.utc).isoformat()
P="/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/candidate/handler/handler.go"
EXPECTED_BYTES=26519
EXPECTED_HASH="7aa17384d70552897cebdc01fd39a6cb2c2b230b15929ea6bb73f43ac5ce77d4"
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns","st_blocks")
def meta(s): return {k:str(getattr(s,k)) for k in FIELDS}
def owner(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def check(v,m):
    if not v: raise RuntimeError(m)
dirs=[]; fd=None; result={"scope":"one fixed retained original SDK source file; no compiler, child, cache census, application/account operation or output file","startedUTC":START,"path":P,"metadataFieldsDecimalStrings":list(FIELDS),"regularPayloadFilesOpened":0,"bytesRead":0,"childrenStarted":0,"outputFilesCreated":0}
try:
    r=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
    dirs.append(("/",r,meta(os.fstat(r))))
    current="/"
    for part in P.strip("/").split("/")[:-1]:
        parent=dirs[-1][1]
        before=os.stat(part,dir_fd=parent,follow_symlinks=False)
        check(stat.S_ISDIR(before.st_mode),"non-directory ancestor")
        nxt=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parent)
        check(meta(before)==meta(os.fstat(nxt)),"ancestor open identity changed")
        current=current.rstrip("/")+"/"+part
        dirs.append((current,nxt,meta(before)))
        if current=="/var/lib": check(owner(before)==[2049,83657,16877,0,0],"varlib owner")
        if current.endswith("/metadata1"): raise RuntimeError("unexpected shortened root")
        if current=="/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/candidate":
            check(owner(before)==[2049,2894345,16832,0,0],"candidate owner")
    name="handler.go"; parent=dirs[-1][1]
    before=os.stat(name,dir_fd=parent,follow_symlinks=False)
    check(stat.S_ISREG(before.st_mode),"source is not regular")
    check(before.st_size==EXPECTED_BYTES,"source size")
    check(stat.S_IMODE(before.st_mode)==384,"source mode")
    fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=parent)
    result["regularPayloadFilesOpened"]=1
    opened=meta(os.fstat(fd)); check(opened==meta(before),"source open identity")
    chunks=[]; count=0
    while True:
        b=os.read(fd,min(65536,EXPECTED_BYTES+1-count))
        if not b: break
        chunks.append(b); count+=len(b)
        check(count<=EXPECTED_BYTES,"source longer than pin")
    data=b"".join(chunks); result["bytesRead"]=len(data)
    check(len(data)==EXPECTED_BYTES,"source short read")
    digest=hashlib.sha256(data).hexdigest(); check(digest==EXPECTED_HASH,"source sha256")
    after=meta(os.fstat(fd)); final=meta(os.stat(name,dir_fd=parent,follow_symlinks=False))
    check(meta(before)==opened==after==final,"source metadata changed")
    result["file"]={"before":meta(before),"opened":opened,"after":after,"finalPath":final,"bytes":len(data),"sha256":digest,"contentBase64":base64.b64encode(data).decode("ascii")}
    result["directories"]=[]
    for i,(path,d,bef) in enumerate(dirs):
        aft=meta(os.fstat(d))
        path_now=meta(os.lstat("/")) if i==0 else meta(os.stat(path.rsplit("/",1)[-1],dir_fd=dirs[i-1][1],follow_symlinks=False))
        check(bef==aft==path_now,"ancestor changed: "+path)
        result["directories"].append({"path":path,"before":bef,"after":aft,"finalPath":path_now})
    result["status"]="PASS_EXACT_SOURCE_READ_ONLY"
except BaseException as e:
    result["status"]="FAIL"; result["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
    if fd is not None: os.close(fd)
    for path,d,bef in reversed(dirs): os.close(d)
    result["heldDescriptorsClosed"]=True
    result["finishedUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
    signal.alarm(0)
print(json.dumps(result,separators=(",",":")),flush=True)
raise SystemExit(0 if result["status"]=="PASS_EXACT_SOURCE_READ_ONLY" else 1)
