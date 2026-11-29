import sys
sys.dont_write_bytecode=True
import os,stat,json,base64,gzip,hashlib,time,resource,signal
SPECS=json.loads("[{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/source-inputs-before.json\",\"root\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1\",\"rootOwner\":[\"2049\",\"2897946\",\"16832\",\"0\",\"0\"],\"fileDevice\":\"2049\",\"fileOwner\":[\"0\",\"0\"],\"expectedPermissions\":384,\"expectedIdentity10\":[\"2049\",\"2899254\",\"33152\",\"0\",\"0\",\"1\",\"719437\",\"1795936961764118736\",\"1795936961764118736\",\"1795936961764118736\"],\"bytes\":719437,\"sha256\":\"7ad1029ee83eeab85b5a55b1d4894551cd3d1c525713c639b1c81fd66add85a8\",\"cap\":719437}]")
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(4,5))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
START=time.monotonic()
CHUNK_BYTES=49152
MAX_GZIP_BYTES=723533
MAX_STDOUT_BYTES=98304
CANDIDATE_OWNER=["2049","2898352","16832","0","0"]
OFFSET=None
terminal_started=False
def alarm(sig,frame): raise TimeoutError("ten-second fixed read bound")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
MEMORY={"scope":"current-exec-sampled-status-and-current-smaps-rollup-with-hard-AS",
        "hardAddressSpaceBytes":67108864,"residentCeilingBytes":67108864,
        "sampleAttempts":0,"maximumSampleAttempts":64,"last":None,
        "maximumVmHWMBytes":0,"maximumVmSizeBytes":0,"maximumSmapsRssBytes":0,
        "maximumLifetimeRusageRSSBytes":0,"lifetimeRusageIsAdmissionMetric":False,
        "procMetadataBytesRead":0,
        "reportedSnapshot":"through-frame-serialization; later terminal checks require original exit0"}
def check_deadline():
    if time.monotonic()-START>=10: raise TimeoutError("ten-second fixed read bound")
def memory_read(path,cap):
    check_deadline()
    need(path in ("/proc/self/status","/proc/self/smaps_rollup"),"fixed self-memory path")
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
    try:
        need(stat.S_ISREG(os.fstat(fd).st_mode),"ordinary self-memory metadata")
        data=bytearray()
        while True:
            check_deadline()
            chunk=os.read(fd,min(4096,cap-len(data)+1))
            if not chunk: break
            MEMORY["procMetadataBytesRead"]+=len(chunk)
            need(len(data)+len(chunk)<=cap,"bounded self-memory metadata before growth")
            data.extend(chunk)
        return bytes(data)
    finally:
        try: os.close(fd)
        except BaseException as exc:
            R["cleanupErrors"].append("self-memory descriptor: "+str(exc)[:100])
            raise
def memory_fields(raw,keys):
    values={}
    for line in raw.splitlines():
        for key in keys:
            if line.startswith(key+b":"):
                need(key not in values,"unique self-memory field")
                parts=line[len(key)+1:].split()
                need(len(parts)==2 and parts[1]==b"kB" and 0<len(parts[0])<=20
                     and parts[0].isdigit(),"bounded decimal kB memory field")
                values[key]=int(parts[0])*1024
    need(set(values)==set(keys),"all exact self-memory fields")
    return values
def check():
    check_deadline()
    need(MEMORY["sampleAttempts"]<MEMORY["maximumSampleAttempts"],"finite self-memory samples")
    MEMORY["sampleAttempts"]+=1
    lifetime=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
    sample={"complete":False,"lifetimeRusageRSSBytes":lifetime}
    MEMORY["last"]=sample
    MEMORY["maximumLifetimeRusageRSSBytes"]=max(MEMORY["maximumLifetimeRusageRSSBytes"],lifetime)
    status=memory_fields(memory_read("/proc/self/status",32768),(b"VmHWM",b"VmRSS",b"VmSize"))
    sample.update({"VmHWMBytes":status[b"VmHWM"],"VmRSSBytes":status[b"VmRSS"],
                   "VmSizeBytes":status[b"VmSize"]})
    rollup=memory_fields(memory_read("/proc/self/smaps_rollup",16384),(b"Rss",))
    sample["smapsRollupRssBytes"]=rollup[b"Rss"]
    sample["complete"]=True
    MEMORY["maximumVmHWMBytes"]=max(MEMORY["maximumVmHWMBytes"],status[b"VmHWM"])
    MEMORY["maximumVmSizeBytes"]=max(MEMORY["maximumVmSizeBytes"],status[b"VmSize"])
    MEMORY["maximumSmapsRssBytes"]=max(MEMORY["maximumSmapsRssBytes"],rollup[b"Rss"])
    need(resource.getrlimit(resource.RLIMIT_AS)==(67108864,67108864),"unchanged hard64MiB address-space limit")
    need(0<status[b"VmSize"]<=67108864 and 0<status[b"VmHWM"]<=67108864
         and 0<status[b"VmRSS"]<=67108864 and 0<rollup[b"Rss"]<=67108864,
         "64 MiB current-exec/address-space/current-residency ceiling")
    need(not R["cleanupErrors"],"self-memory descriptors all closed")
    check_deadline()
def meta(s):
    return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def need(v,msg):
    if not v: raise RuntimeError(msg)
R={"schema":"pinkha-sdk827-source-audit-read-observation-v1","status":"FAIL","started_ns":str(time.time_ns()),"payloadBytesRead":0,"children":0,"targetWrites":0,"rows":[],"cleanupErrors":[]}
fds=[]
success=False
try:
    need(os.uname().nodename=="torah-social" and os.geteuid()==0 and os.getegid()==0,"fixed Oracle NOATIME owner")
    need(len(sys.argv)==3 and sys.argv[1]=="--offset","exact --offset argument only")
    offset_text=sys.argv[2]
    need(0<len(offset_text)<=7 and offset_text.isascii() and offset_text.isdecimal()
         and (offset_text=="0" or offset_text[0]!="0"),"canonical nonnegative offset")
    OFFSET=int(offset_text)
    need(0<=OFFSET<MAX_GZIP_BYTES and OFFSET%CHUNK_BYTES==0,"fixed absolute compressed-byte offset")
    check()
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
        root_fd=fd
        root_before=ancestors[-1][1]
        root_opened=meta(os.fstat(root_fd))
        need(root_opened==root_before and root_opened[:5]==spec["rootOwner"],"source root complete before/open identity")
        candidate_before=meta(os.stat("candidate",dir_fd=root_fd,follow_symlinks=False))
        need(candidate_before[:5]==CANDIDATE_OWNER and stat.S_ISDIR(int(candidate_before[2])),"fixed current827 candidate owner")
        candidate_fd=os.open("candidate",flags,dir_fd=root_fd);fds.append(candidate_fd)
        candidate_opened=meta(os.fstat(candidate_fd))
        need(candidate_opened==candidate_before,"candidate complete before/open identity")
        name=path.rsplit("/",1)[1]
        before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
        need(stat.S_ISREG(int(before[2])) and before[5]=="1","regular single-link source")
        if spec["fileDevice"] is not None: need(before[0]==spec["fileDevice"],"source device")
        if spec["fileOwner"] is not None: need(before[3:5]==spec["fileOwner"],"source ownership")
        if "expectedPermissions" in spec: need(stat.S_IMODE(int(before[2]))==spec["expectedPermissions"],"expected source permissions")
        if "expectedIdentity10" in spec: need(before[:7]+before[8:]==spec["expectedIdentity10"],"exact producer ten-field identity")
        size=int(before[6]);need(0<size<=spec["cap"],"individual fixed source bound")
        if spec["bytes"] is not None: need(size==spec["bytes"],"expected source bytes")
        leaf=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=fd);fds.append(leaf)
        opened=meta(os.fstat(leaf))
        need(opened==before,"source before/open equality")
        data=bytearray()
        while True:
            check()
            chunk=os.read(leaf,min(65536,size-len(data)+1))
            if not chunk: break
            R["payloadBytesRead"]+=len(chunk)
            need(len(data)+len(chunk)<=size and R["payloadBytesRead"]<=719437,"exact aggregate/source bound before growth")
            data.extend(chunk)
        need(len(data)==size,"short source")
        after=meta(os.fstat(leaf))
        leaf_named=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
        need(after==before and leaf_named==before,"source full11 after")
        sha=hashlib.sha256(data).hexdigest()
        if spec["sha256"] is not None: need(sha==spec["sha256"],"expected source hash")
        ancestors_after=[]
        for i,(d,m) in enumerate(ancestors):
            check();current=meta(os.fstat(fds[i]))
            need(current[:5]==m[:5],"ancestor owner changed")
            if i>0:
                named=meta(os.stat(d.rsplit("/",1)[1],dir_fd=fds[i-1],follow_symlinks=False))
                need(named==current,"ancestor descriptor/path equality")
            if d==spec["root"]: need(current==m,"source root full metadata changed")
            ancestors_after.append([d,current])
        final_named=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
        need(final_named==before and meta(os.fstat(leaf))==before,"source final full11")
        root_after=meta(os.fstat(root_fd))
        root_named=meta(os.stat(spec["root"].rsplit("/",1)[1],dir_fd=fds[len(ancestors)-2],follow_symlinks=False))
        candidate_after=meta(os.fstat(candidate_fd))
        candidate_named=meta(os.stat("candidate",dir_fd=root_fd,follow_symlinks=False))
        need(root_after==root_before and root_named==root_before,"root final full11")
        need(candidate_after==candidate_before and candidate_named==candidate_before,"candidate final full11")
        blob=hashlib.sha1()
        blob.update(b"blob "+str(len(data)).encode("ascii")+b"\0")
        blob.update(data)
        R["rows"].append({"path":path,"sourceBytes":len(data),"sourceSHA256":sha,"sourceGitBlob":blob.hexdigest(),
            "producerIdentity10":spec["expectedIdentity10"],
            "beforeMetadata11":before,"openedMetadata11":opened,"afterMetadata11":after,
            "namedMetadata11":leaf_named,"finalNamedMetadata11":final_named,
            "rootBeforeMetadata11":root_before,"rootOpenedMetadata11":root_opened,
            "rootAfterMetadata11":root_after,"rootNamedMetadata11":root_named,
            "candidateBeforeMetadata11":candidate_before,"candidateOpenedMetadata11":candidate_opened,
            "candidateAfterMetadata11":candidate_after,"candidateNamedMetadata11":candidate_named,
            "ancestorRowsBefore":ancestors,"ancestorRowsAfter":ancestors_after,
            "beforeOpenAfterFinalEqual":True,"expectedBytesAndHashEqual":True})
        while fds:
            closing=fds.pop()
            try: os.close(closing)
            except BaseException as exc:
                R["cleanupErrors"].append(str(exc)[:100]);raise
    R["status"]="RAW_AUDIT_READ_VERIFIED_NOT_COMPLETE_TRANSPORT_ACCEPTANCE"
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
def emit(frame):
    global terminal_started
    passing=frame.get("status")=="PASS_CHUNK_ONLY_REQUIRES_COMPLETE_GZIP_AND_RAW_JOIN"
    guard=check if passing else check_deadline
    guard()
    R["allOwnedDescriptorsClosed"]=not R["cleanupErrors"]
    frame["allOwnedDescriptorsClosed"]=R["allOwnedDescriptorsClosed"]
    frame["memoryObservation"]=MEMORY
    frame["failureReportingBypassesOnlyAdmissionMetric"]=not passing
    encoded=json.dumps(frame,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")+b"\n"
    need(len(encoded)<=MAX_STDOUT_BYTES,"96 KiB complete stdout frame")
    output_kind=os.fstat(1).st_mode
    need(stat.S_ISFIFO(output_kind) or stat.S_ISSOCK(output_kind),"provider stdout pipe/socket only")
    guard()
    terminal_started=True
    remaining=memoryview(encoded)
    while remaining:
        guard()
        written=os.write(1,remaining)
        need(written>0,"bounded original stdout progress")
        remaining=remaining[written:]
    guard()
exit_code=1
try:
    check()
    if success:
        need(not R["cleanupErrors"] and R["allOwnedDescriptorsClosed"] and len(R["rows"])==1,
             "exact one completed raw source and all owned descriptors closed")
        need(len(data)==719437 and R["payloadBytesRead"]==719437,"whole exact raw file only")
        # Only the exact original file bytes are compressed. Observation metadata,
        # timestamps, chunk offsets and JSON framing remain outside this stream.
        z=gzip.compress(bytes(data),compresslevel=9,mtime=0)
        check()
        need(0<len(z)<=MAX_GZIP_BYTES,"bounded deterministic gzip representation")
        need(OFFSET<len(z),"offset must select a nonempty actual gzip chunk")
        chunk=z[OFFSET:min(OFFSET+CHUNK_BYTES,len(z))]
        need(0<len(chunk)<=CHUNK_BYTES,"one bounded compressed-byte chunk")
        frame={"schema":"pinkha-sdk827-source-audit-gzip-chunk-v1",
            "status":"PASS_CHUNK_ONLY_REQUIRES_COMPLETE_GZIP_AND_RAW_JOIN",
            "path":SPECS[0]["path"],"offset":OFFSET,"chunkBytes":len(chunk),
            "chunkSHA256":hashlib.sha256(chunk).hexdigest(),
            "gzipBytes":len(z),"gzipSHA256":hashlib.sha256(z).hexdigest(),
            "rawBytes":len(data),"rawSHA256":R["rows"][0]["sourceSHA256"],
            "rawGitBlob":R["rows"][0]["sourceGitBlob"],
            "gzipMtime":0,"gzipCompresslevel":9,"gzipBody":"exact-original-file-bytes-only",
            "chunkLimit":CHUNK_BYTES,"stdoutLimit":MAX_STDOUT_BYTES,
            "body":base64.b64encode(chunk).decode("ascii"),"observation":R,
            "completeTransportQualified":False,"sourceAuditAdmitted":False,
            "requiresOriginalSuccessfulJob":True}
        emit(frame)
        exit_code=0
    else:
        emit({"schema":"pinkha-sdk827-source-audit-gzip-chunk-v1","status":"FAIL_NO_CHUNK",
              "path":SPECS[0]["path"],"offset":OFFSET,"observation":R,
              "completeTransportQualified":False,"sourceAuditAdmitted":False})
except BaseException as exc:
    exit_code=1
    if not terminal_started:
        try:
            emit({"schema":"pinkha-sdk827-source-audit-gzip-chunk-v1","status":"FAIL_NO_CHUNK",
                  "path":SPECS[0]["path"],"offset":OFFSET,
                  "error":type(exc).__name__+": "+str(exc)[:600],
                  "allOwnedDescriptorsClosed":R["allOwnedDescriptorsClosed"],
                  "payloadBytesRead":R["payloadBytesRead"],"children":0,"targetWrites":0,
                  "completeTransportQualified":False,"sourceAuditAdmitted":False})
        except BaseException:
            pass
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(exit_code)
