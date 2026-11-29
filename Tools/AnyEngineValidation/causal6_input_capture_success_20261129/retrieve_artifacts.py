import sys
sys.dont_write_bytecode=True
import os,stat,time,resource,signal,json,hashlib,gzip,base64
CFG=json.loads("{\"root\":\"/var/lib/pinkha-w1-causal6-component-20261129-inputs1\",\"rootOwner\":[\"2049\",\"2897677\",\"16832\",\"0\",\"0\"],\"parentOwner\":[\"2049\",\"83657\",\"16877\",\"0\",\"0\"],\"files\":{\"primary\":{\"bytes\":886082,\"identity\":[\"2049\",\"2897678\",\"33152\",\"0\",\"0\",\"1\",\"886082\",\"1736\",\"1795932152663744470\",\"1795932152663744470\",\"1795932152663744470\"],\"path\":\"/var/lib/pinkha-w1-causal6-component-20261129-inputs1/source-inputs.json\",\"sha256\":\"45b9854e952b4a60a456aff5f980dca08f9e4da06d11460547e580a8e8b3e78c\"},\"terminal\":{\"bytes\":726,\"identity\":[\"2049\",\"2897679\",\"33152\",\"0\",\"0\",\"1\",\"726\",\"8\",\"1795932152994746375\",\"1795932152994746375\",\"1795932152994746375\"],\"path\":\"/var/lib/pinkha-w1-causal6-component-20261129-inputs1/terminal-candidate.json\",\"sha256\":\"95d6a872ef5504f44d05c0812b7b660685ac7625b5faa690a517ab0c6cf22b28\"}}}")
START=time.monotonic()
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(4,5))
resource.setrlimit(resource.RLIMIT_NOFILE,(16,16))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
def alarm(sig,frame): raise TimeoutError("fifteen-second original artifact retrieval bound")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,15)
def need(v,m):
    if not v: raise RuntimeError(m)
def check():
    need(time.monotonic()-START<10,"ten-second artifact retrieval work bound")
    need(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=67108864,"64MiB RSS bound")
def meta(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
fds=[]
R={"schema":"pinkha-causal6-original-artifact-gzip-chunk-v1","status":"FAIL","children":0,"targetWrites":0,"compilerInvocations":0,"testMethodsExecuted":0,"runtimeAdmission":False,"cleanupErrors":[],"payloadBytesRead":0}
success=False
try:
    need(os.uname().nodename=="torah-social" and os.geteuid()==0,"fixed Oracle owner")
    need(len(sys.argv)==3 and sys.argv[1] in CFG["files"] and sys.argv[2] in ("0","49152","98304","147456","196608","245760"),"fixed artifact and bounded offset")
    target=sys.argv[1];offset=int(sys.argv[2]);spec=CFG["files"][target];path=spec["path"]
    R.update({"target":target,"offset":offset,"path":path,"expectedBytes":spec["bytes"],"expectedSHA256":spec["sha256"]})
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
    fd=os.open("/",flags);fds.append(fd);chain=[["/",meta(os.fstat(fd))]];built=""
    for name in path.split("/")[1:-1]:
        check();before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
        need(stat.S_ISDIR(int(before[2])) and before[0]=="2049","ordinary same-device directory")
        child=os.open(name,flags,dir_fd=fd);fds.append(child)
        need(meta(os.fstat(child))==before,"directory before/open full11")
        built+="/"+name;chain.append([built,before])
        if built=="/var/lib": need(before[:5]==CFG["parentOwner"],"fixed /var/lib owner")
        if built==CFG["root"]: need(before[:5]==CFG["rootOwner"],"fixed capture root owner")
        fd=child
    def names():
        found=[]
        with os.scandir(fd) as es:
            for e in es:
                check();need(len(found)<2,"closed two-file artifact root")
                found.append(e.name)
        need(sorted(found)==["source-inputs.json","terminal-candidate.json"],"exact original artifact names")
        return sorted(found)
    original_names=names()
    name=path.rsplit("/",1)[1];before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
    need(before==spec["identity"] and stat.S_ISREG(int(before[2])) and before[5]=="1","exact artifact full11")
    need(0<spec["bytes"]<=1048576,"1MiB artifact bound")
    leaf=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(leaf)
    need(meta(os.fstat(leaf))==before,"artifact before/open full11")
    data=bytearray()
    while True:
        check();part=os.read(leaf,min(65536,spec["bytes"]-len(data)+1))
        if not part: break
        data.extend(part);R["payloadBytesRead"]=len(data);need(len(data)<=spec["bytes"],"artifact grew")
    need(len(data)==spec["bytes"] and hashlib.sha256(data).hexdigest()==spec["sha256"],"whole original artifact exact bytes/hash")
    need(meta(os.fstat(leaf))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"artifact after-read full11")
    z=gzip.compress(bytes(data),compresslevel=9,mtime=0)
    need(len(z)<=262144 and offset<len(z),"bounded gzip and existing requested offset")
    part=z[offset:offset+49152]
    need(0<len(part)<=49152,"bounded gzip chunk")
    need(names()==original_names,"final exact artifact namespace")
    for i,(d,old) in enumerate(chain):
        check();now=meta(os.fstat(fds[i]))
        named=meta(os.stat("/",follow_symlinks=False)) if i==0 else meta(os.stat(d.rsplit("/",1)[1],dir_fd=fds[i-1],follow_symlinks=False))
        need(now[:5]==old[:5] and named[:5]==old[:5] and now==named,"ancestor path/descriptor owner equality")
        if d==CFG["root"]: need(now==old,"capture root full11 unchanged")
    need(meta(os.fstat(leaf))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"artifact final full11")
    R.update({"gzipBytes":len(z),"gzipSHA256":hashlib.sha256(z).hexdigest(),"chunkBytes":len(part),"chunkSHA256":hashlib.sha256(part).hexdigest(),"chunkBase64":base64.b64encode(part).decode("ascii"),"lastChunk":offset+len(part)==len(z),"fullMetadata11":before,"ancestorRows":chain,"wholeOriginalArtifactReadAndHashEqual":True,"beforeOpenAfterFinalFull11Equal":True,"exactTwoFileNamespace":original_names})
    success=True
except BaseException as exc:
    R["error"]=type(exc).__name__+": "+str(exc)[:1000]
finally:
    for fd in reversed(fds):
        try: os.close(fd)
        except BaseException as exc: R["cleanupErrors"].append(type(exc).__name__+": "+str(exc)[:160])
R["allOwnedDescriptorsClosed"]=not R["cleanupErrors"]
success=success and R["allOwnedDescriptorsClosed"]
R["status"]="PASS_EXACT_ORIGINAL_ARTIFACT_GZIP_CHUNK_NOT_RUNTIME_ACCEPTANCE" if success else "FAIL"
R["secondsBeforeStdout"]=time.monotonic()-START
wire=json.dumps(R,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode()+b"\n"
need(len(wire)<=102400,"100KiB whole original wire bound")
if success: check()
sys.stdout.buffer.write(wire);sys.stdout.buffer.flush()
if success: check()
need(time.monotonic()-START<15,"outer final deadline")
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if success else 1)
