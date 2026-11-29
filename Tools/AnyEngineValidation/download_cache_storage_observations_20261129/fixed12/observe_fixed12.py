import os,stat,json,signal,resource,datetime
resource.setrlimit(resource.RLIMIT_AS,(128*1024*1024,128*1024*1024))
resource.setrlimit(resource.RLIMIT_CPU,(5,6))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def alarm(*a): raise TimeoutError("fixed metadata 15s")
signal.signal(signal.SIGALRM,alarm);signal.alarm(15)
FIXED=json.loads("[\"/root/go/pkg/mod/cache/download/github.com/anyproto/any-store/v2/@v/v2.5.0.zip\",\"/root/go/pkg/mod/cache/download/github.com/anyproto/lexid/@v/v0.0.6.zip\",\"/root/go/pkg/mod/cache/download/github.com/cespare/xxhash/v2/@v/v2.3.0.zip\",\"/root/go/pkg/mod/cache/download/github.com/klauspost/compress/@v/v1.20.3.zip\",\"/root/go/pkg/mod/cache/download/github.com/mr-tron/base58/@v/v1.3.0.zip\",\"/root/go/pkg/mod/cache/download/github.com/rivo/uniseg/@v/v0.4.7.zip\",\"/root/go/pkg/mod/cache/download/github.com/valyala/fastjson/@v/v1.6.10.zip\",\"/root/go/pkg/mod/cache/download/github.com/zeebo/xxh3/@v/v1.1.0.zip\",\"/root/go/pkg/mod/cache/download/golang.org/x/crypto/@v/v0.58.0.zip\",\"/root/go/pkg/mod/cache/download/golang.org/x/exp/@v/v0.0.0-20260908205506-85c1c2202aba.zip\",\"/root/go/pkg/mod/cache/download/golang.org/x/sys/@v/v0.49.0.zip\",\"/root/go/pkg/mod/cache/download/golang.org/x/text/@v/v0.43.0.zip\"]")
TOOLCHAIN="/root/go/pkg/mod/cache/download/golang.org/toolchain/@v"
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_blocks","st_atime_ns","st_mtime_ns","st_ctime_ns")
def meta(s): return {k:str(getattr(s,k)) for k in FIELDS}
def require(v,m):
    if not v: raise RuntimeError(m)
def openchain(path):
    held=[]
    try:
        d=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME)
        held.append(("/",d,meta(os.fstat(d))))
        full=""
        for part in path.strip("/").split("/"):
            full+="/"+part
            s=os.stat(part,dir_fd=held[-1][1],follow_symlinks=False)
            require(stat.S_ISDIR(s.st_mode) and s.st_dev==2049,"nonordinary root-device ancestor")
            n=os.open(part,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=held[-1][1])
            require(meta(s)==meta(os.fstat(n)),"ancestor open changed")
            held.append((full,n,meta(s)))
            if full=="/root/go/pkg/mod":
                require([s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]==[2049,529231,16877,0,0],"module root owner")
        return held
    except BaseException:
        for _,d,_ in reversed(held): os.close(d)
        raise
def closechain(held):
    try:
        for i,(p,d,before) in enumerate(held):
            now=meta(os.fstat(d))
            named=meta(os.lstat("/")) if i==0 else meta(os.stat(p.rsplit("/",1)[-1],dir_fd=held[i-1][1],follow_symlinks=False))
            require(before==now==named,"ancestor metadata changed")
    finally:
        for _,d,_ in reversed(held): os.close(d)
R={"schema":"pinkha-fixed-download-archive-path-metadata-v1","startedUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"fixedPaths":FIXED,"optionalImmediateDirectory":TOOLCHAIN,"scope":"Twelve derived protocol ZIP paths plus one optional fixed immediate toolchain directory; no recursive walk, payload, xattr, symlink follow, outputs or children. Distinct narrow observation; prior incomplete censuses remain unchanged.","fixed":[],"toolchain":{},"regularPayloadFilesOpened":0,"payloadBytesRead":0,"xattrReads":0,"outputFilesCreated":0,"childrenStarted":0,"reclaimableBytesQualified":0}
try:
    for path in FIXED:
        held=None
        try:
            parent,name=path.rsplit("/",1)
            held=openchain(parent)
            try: s=os.stat(name,dir_fd=held[-1][1],follow_symlinks=False)
            except FileNotFoundError:
                R["fixed"].append({"path":path,"status":"ABSENT"});continue
            before=meta(s)
            after=meta(os.stat(name,dir_fd=held[-1][1],follow_symlinks=False))
            require(before==after,"fixed leaf changed")
            R["fixed"].append({"path":path,"status":"OBSERVED_METADATA_ONLY","regular":stat.S_ISREG(s.st_mode),"rootDevice":s.st_dev==2049,"logicalBytes":s.st_size,"allocatedBytes":s.st_blocks*512,"before":before,"after":after})
        except FileNotFoundError as e:
            R["fixed"].append({"path":path,"status":"PARENT_COMPONENT_ABSENT","missing":e.filename})
        finally:
            if held is not None: closechain(held)
    held=None
    try:
        held=openchain(TOOLCHAIN);fd=held[-1][1];rows=[];seen=0
        with os.scandir(fd) as entries:
            for e in entries:
                seen+=1;require(seen<=512,"512 immediate toolchain entries")
                if not e.name.endswith(".zip"): continue
                require(len(rows)<128,"128 immediate toolchain ZIP rows")
                s=os.stat(e.name,dir_fd=fd,follow_symlinks=False)
                rows.append({"path":TOOLCHAIN+"/"+e.name,"status":"OBSERVED_METADATA_ONLY","regular":stat.S_ISREG(s.st_mode),"rootDevice":s.st_dev==2049,"logicalBytes":s.st_size,"allocatedBytes":s.st_blocks*512,"before":meta(s)})
        for row in rows:
            aft=meta(os.stat(row["path"].rsplit("/",1)[-1],dir_fd=fd,follow_symlinks=False))
            require(aft==row["before"],"toolchain ZIP metadata changed")
            row["after"]=aft
        rows.sort(key=lambda x:(-x["allocatedBytes"],x["path"]))
        R["toolchain"]={"status":"OBSERVED_METADATA_ONLY","entriesExamined":seen,"matchingZipRows":len(rows),"top20":rows[:20],"rowsOmitted":max(0,len(rows)-20)}
    except FileNotFoundError as e:
        R["toolchain"]={"status":"DIRECTORY_COMPONENT_ABSENT","missing":e.filename}
    finally:
        if held is not None: closechain(held)
    R["status"]="COMPLETED_FIXED_METADATA_OBSERVATION_NOT_ADMISSION"
except BaseException as e:
    R["status"]="INCOMPLETE_FIXED_METADATA_OBSERVATION_NOT_ADMISSION"
    R["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
    R["finishedUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
    signal.alarm(0)
out=json.dumps(R,separators=(",",":"))
require(len(out.encode())<=65536,"64KiB output bound")
print(out,flush=True)
raise SystemExit(0 if R["status"].startswith("COMPLETED") else 1)
