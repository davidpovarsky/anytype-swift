#!/usr/bin/python3
"""Unbound six-control GNU installer transport scaffold; no dispatch binding."""
import base64
import hashlib
import json
import os
from pathlib import PurePosixPath
import re
import resource
import signal
import stat
import struct
import zlib
import sys
import time

PAYLOAD_JSON = None
PAYLOAD_SHA256 = None
EXPECTED_CONTROL_BYTES = None
PREP = None
OUTPUT = None
PARENT = "/var/lib"
FIXED_OWNERS = {"/":[2049,2,16877,0,0],"/var":[2049,83656,16877,0,0],
                PARENT:[2049,83657,16877,0,0]}
NAMES = ["gnu_seam.py","gnu_boundary_probe.py","gnu_inputs.py","gnu-packet.json","gnu-retained-attempt3.json","gnu-current-transition.json"]
PYTHON_NAMES = set(NAMES[:3])
START = time.monotonic()
ABSOLUTE = START + 20.0
DEADLINE = START + 18.0
ROOT_INITIAL, ROOT_LIVE = 1090519040,1073741824
DEV_LIVE = 536870912
MEM_INITIAL, MEM_LIVE = 1073741824,1073741824
OWN_CAP, SOURCE_CAP, INDIVIDUAL_CAP = 1048576,1048576,262144
DIR_RESERVE, PARENT_RESERVE = 65536,65536
FDS = {}
ORPHAN = None
SCANNER = None
CLOSE_ERRORS = []
LIMIT_OBSERVATIONS = []
OWNED_SIGNALS = {signal.SIGALRM, signal.SIGTERM, signal.SIGINT}
CREATED = []
ROWS = []
PREP_OWNER = None
CURRENT = "before source admission"
SELF_RECORD = None

def need(value,message):
    if not value:
        raise RuntimeError(message)

def check_time():
    need(time.monotonic() < DEADLINE,"finite installation deadline")

def stop(_number,_frame):
    raise RuntimeError("finite installation interrupted")

def ident(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def close_error(label,error):
    if len(CLOSE_ERRORS)<48:
        CLOSE_ERRORS.append(label+": "+type(error).__name__+": "+str(error)[:256])

def custody():
    held=list(FDS.values())+([] if ORPHAN is None else [ORPHAN])
    return {"ownedDescriptors":len(held),"ownedScanners":int(SCANNER is not None),
            "uncertainDescriptors":[{"fd":r["fd"],"path":r["path"]}
                for r in held if r["uncertainClose"]],
            "uncertainScannerClose":SCANNER is not None and SCANNER["uncertainClose"],
            "closeErrors":list(CLOSE_ERRORS),
            "allClosed":not FDS and ORPHAN is None and SCANNER is None and not CLOSE_ERRORS}

def own_open(path,flags,mode=0o600,dir_fd=None):
    global ORPHAN
    check_time()
    need(ORPHAN is None and
         len(FDS)+int(SCANNER is not None)<48,"bounded live owned handles")
    entry={"fd":None,"path":str(path),"uncertainClose":False}
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        ORPHAN=entry
        try:
            fd=os.open(path,flags|os.O_CLOEXEC,mode,dir_fd=dir_fd)
        except BaseException:
            ORPHAN=None
            raise
        entry["fd"]=fd
        try:
            FDS[fd]=entry
        except BaseException:
            entry["uncertainClose"]=True
            try:
                os.close(fd)
            except BaseException as error:
                close_error("registration cleanup",error)
            else:
                ORPHAN=None
            raise
        ORPHAN=None
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close(fd):
    if fd is None:
        return
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        need(fd in FDS,"only close a registered owned descriptor")
        row=FDS[fd]
        need(not row["uncertainClose"],"never retry an uncertain numeric descriptor")
        row["uncertainClose"]=True
        try:
            os.close(fd)
        except BaseException as error:
            close_error("owned descriptor",error)
            raise
        else:
            del FDS[fd]
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close_scanner():
    global SCANNER
    if SCANNER is None:
        return
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        need(not SCANNER["uncertainClose"],"never retry uncertain iterator closure")
        SCANNER["uncertainClose"]=True
        try:
            SCANNER["iterator"].close()
        except BaseException as error:
            close_error("owned scanner",error)
            raise
        else:
            SCANNER=None
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def cleanup():
    if SCANNER is not None and not SCANNER["uncertainClose"]:
        try:
            close_scanner()
        except BaseException as error:
            if SCANNER is None or not SCANNER["uncertainClose"]:
                close_error("scanner cleanup bookkeeping",error)
    for fd in tuple(FDS):
        if FDS[fd]["uncertainClose"]:
            continue
        try:
            close(fd)
        except BaseException as error:
            if fd not in FDS or not FDS[fd]["uncertainClose"]:
                close_error("descriptor cleanup bookkeeping",error)

def preserve_inherited_limits():
    specs=(("AS",resource.RLIMIT_AS,268435456,268435456),
           ("CPU",resource.RLIMIT_CPU,15,18),
           ("NOFILE",resource.RLIMIT_NOFILE,64,64),
           ("FSIZE",resource.RLIMIT_FSIZE,262144,262144),
           ("CORE",resource.RLIMIT_CORE,0,0))
    for name,kind,soft_cap,hard_cap in specs:
        before=resource.getrlimit(kind)
        need(all(type(v) is int and (v>=0 or v==resource.RLIM_INFINITY)
                 for v in before),"recognized inherited limit pair")
        hard=hard_cap if before[1]==resource.RLIM_INFINITY else min(before[1],hard_cap)
        soft=min(soft_cap,hard) if before[0]==resource.RLIM_INFINITY else min(before[0],soft_cap,hard)
        LIMIT_OBSERVATIONS.append({"name":name,"softCeiling":soft_cap,"hardCeiling":hard_cap,
            "before":[str(v) for v in before],"requested":[str(soft),str(hard)],"applied":None})
    for (_name,kind,_soft,_hard),row in zip(specs,LIMIT_OBSERVATIONS):
        pair=tuple(int(v) for v in row["requested"])
        resource.setrlimit(kind,pair)
        actual=resource.getrlimit(kind)
        row["applied"]=[str(v) for v in actual]
        need(actual==pair,"exact applied non-raising resource pair")

def physical(path,flags,mode=0o600):
    need(type(path) is str and path.startswith("/") and
         str(PurePosixPath(path))==path and "\\" not in path and
         ".." not in path.split("/"),"canonical absolute physical path")
    if path=="/":
        return own_open(path,flags|os.O_NOFOLLOW,mode)
    parts=path.split("/")[1:]
    parent=own_open("/",os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        for part in parts[:-1]:
            nxt=own_open(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW,dir_fd=parent)
            close(parent)
            parent=nxt
        return own_open(parts[-1],flags|os.O_NOFOLLOW,mode,dir_fd=parent)
    finally:
        close(parent)

def metadata(path):
    fd=physical(path,os.O_PATH)
    try:
        return ident(os.fstat(fd))
    finally:
        close(fd)

def absent(path):
    try:
        metadata(path)
    except FileNotFoundError:
        return True
    return False

def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def unique(pairs):
    out={}
    for key,value in pairs:
        need(key not in out,"duplicate JSON key")
        out[key]=value
    return out

def bad_constant(value):
    raise RuntimeError("nonfinite JSON constant "+value)

def parse(raw):
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad_constant)

def whole(path,maximum,expected=None):
    check_time()
    before=metadata(path)
    need(stat.S_ISREG(before[2]) and before[5]==1 and 0<before[6]<=maximum,
         "bounded single-link ordinary input "+path)
    if expected is not None:
        need(before[6]==expected["bytes"],"whole input byte declaration")
    fd=physical(path,os.O_RDONLY|os.O_NOATIME)
    try:
        need(ident(os.fstat(fd))==before,"whole input open identity")
        chunks,total=[],0
        while True:
            check_time()
            part=os.read(fd,min(65536,maximum+1-total))
            if not part:
                break
            total+=len(part)
            need(total<=before[6],"whole input grew")
            chunks.append(part)
        raw=b"".join(chunks)
        need(len(raw)==before[6] and ident(os.fstat(fd))==before and
             metadata(path)==before,"whole input full eleven fields unchanged")
    finally:
        close(fd)
    sha=hashlib.sha256(raw).hexdigest()
    blob=git_blob(raw)
    if expected is not None:
        need(sha==expected["sha256"] and blob==expected["gitBlob"],"whole SHA/Git input pin")
    return raw,{"path":path,"bytes":len(raw),"sha256":sha,"gitBlob":blob,"identity":before}

def memory():
    fd=own_open("/proc/meminfo",os.O_RDONLY|os.O_NOFOLLOW)
    try:
        chunks,total=[],0
        while True:
            check_time()
            part=os.read(fd,min(4096,65537-total))
            if not part:
                break
            total+=len(part)
            need(total<=65536,"bounded current memory observation")
            chunks.append(part)
        raw=b"".join(chunks)
    finally:
        close(fd)
    rows=[line for line in raw.splitlines() if line.startswith(b"MemAvailable:")]
    need(len(rows)==1,"one MemAvailable row")
    fields=rows[0].split()
    need(len(fields)==3 and fields[1].isdigit() and fields[2]==b"kB","exact memory units")
    return int(fields[1])*1024

def static_inputs():
    for path,owner in FIXED_OWNERS.items():
        check_time()
        need(metadata(path)[:5]==owner,"fixed physical directory owner "+path)
    need(absent(OUTPUT),"GNU runtime evidence output remains absent")

def names(fd):
    global SCANNER
    check_time()
    need(SCANNER is None and ORPHAN is None and len(FDS)<48,
         "one scanner within unchanged owned-handle bound")
    entry={"iterator":None,"uncertainClose":False}
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,OWNED_SIGNALS)
    try:
        SCANNER=entry
        try:
            entry["iterator"]=os.scandir(fd)
        except BaseException:
            SCANNER=None
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    found=[]
    try:
        for item in entry["iterator"]:
            check_time()
            need(len(found)<6,"six-name bound before append")
            found.append(item.name)
    finally:
        close_scanner()
    return sorted(found)

def charged():
    if PREP_OWNER is None:
        return 0
    fd=physical(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        root=ident(os.fstat(fd))
        need(root[:5]==PREP_OWNER and stat.S_IMODE(root[2])==0o700,
             "new preparation exact owner")
        current=names(fd)
        need(set(current)=={row["path"].rsplit("/",1)[1] for row in ROWS} or
             set(current)=={p.rsplit("/",1)[1] for p in CREATED if p!=PREP},
             "only already-created declared files")
        total=max(4096,root[7]*512)
        need(total<=DIR_RESERVE,"bounded newly owned directory allocation")
        for name in current:
            check_time()
            need(name in NAMES,"declared control name")
            st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            need(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_uid==st.st_gid==0 and
                 stat.S_IMODE(st.st_mode)==0o600,"new owned ordinary control")
            total+=max(st.st_size,st.st_blocks*512)
        need(total<=OWN_CAP,"one-MiB six-control installation allocation cap")
        return total
    finally:
        close(fd)

def resources(reserve=0,initial=False):
    check_time()
    static_inputs()
    v=os.statvfs("/")
    free=v.f_bavail*v.f_frsize
    dev=os.statvfs("/mnt/development")
    development_free=dev.f_bavail*dev.f_frsize
    need(development_free>=DEV_LIVE,"unchanged GNU DEV live floor")
    mem=memory()
    used=charged()
    need(type(reserve) is int and 0<=reserve<=OWN_CAP,"bounded remaining reservation")
    need(free>=ROOT_LIVE+reserve and (not initial or free>=ROOT_INITIAL),
         "unchanged ROOT initial/live floor plus exact remaining reservation")
    need(mem>=(MEM_INITIAL if initial else MEM_LIVE),"unchanged installer memory floor")
    return {"rootFreeBytes":free,"developmentFreeBytes":development_free,
            "MemAvailableBytes":mem,"ownedAllocationBytes":used,
            "remainingReservationBytes":reserve}

def rounded(size):
    return ((size+4095)//4096)*4096

def perform():
    global CURRENT,PREP_OWNER,SELF_RECORD
    need(type(PAYLOAD_JSON) is str and type(PAYLOAD_SHA256) is str and
         type(PREP) is str and type(OUTPUT) is str and
         type(EXPECTED_CONTROL_BYTES) is int and 0<EXPECTED_CONTROL_BYTES<=OWN_CAP,
         "all five exact source literals must be independently bound before installation")
    need(sys.platform=="linux" and os.uname().machine=="aarch64" and
         os.uname().nodename=="torah-social" and os.getuid()==os.geteuid()==0,
         "existing root Oracle Linux aarch64 source installer")
    need(len(sys.argv)==7 and sys.argv[1::2]==
         ["--source-bytes","--source-sha256","--source-git-blob"] and
         re.fullmatch(r"[1-9][0-9]{0,7}",sys.argv[2]) and
         re.fullmatch(r"[0-9a-f]{64}",sys.argv[4]) and
         re.fullmatch(r"[0-9a-f]{40}",sys.argv[6]),"closed mandatory installer source tuple")
    own_path=os.path.abspath(__file__)
    need(PurePosixPath(own_path).name=="install_journal68_gnu_controls.py",
         "fixed installer basename")
    need(absent(PREP),"exclusive preparation has never been created")
    initial=resources(initial=True)
    self_raw,SELF_RECORD=whole(own_path,SOURCE_CAP,
        {"bytes":int(sys.argv[2]),"sha256":sys.argv[4],"gitBlob":sys.argv[6]})
    del self_raw
    CURRENT="decode and qualify six embedded controls"
    need(len(PAYLOAD_JSON)<=1048576,"bounded embedded payload JSON")
    packet_raw=PAYLOAD_JSON.encode("ascii")
    need(len(packet_raw)<=1048576 and hashlib.sha256(packet_raw).hexdigest()==PAYLOAD_SHA256,
         "exact embedded payload packet")
    payload=parse(packet_raw)
    need(type(payload) is dict and set(payload)=={"schema","rows","totalBytes"} and
         payload["schema"]=="pinkha-journal68-gnu-six-control-payload-v3" and
         type(payload["rows"]) is list and len(payload["rows"])==6,"closed six-control packet")
    decoded=[]
    total=0
    for row in payload["rows"]:
        check_time()
        common={"name","bytes","sha256","gitBlob","mode"}
        compressed=len(decoded) in (2,5)
        transport={"encoding","gzipBytes","gzipSHA256","gzipBase64"} if compressed else {"base64"}
        need(type(row) is dict and set(row)==common|transport and
             row["name"]==NAMES[len(decoded)] and row["mode"]==384 and
             type(row["bytes"]) is int and 0<row["bytes"]<=INDIVIDUAL_CAP and
             re.fullmatch(r"[0-9a-f]{64}",row["sha256"]) and
             re.fullmatch(r"[0-9a-f]{40}",row["gitBlob"]),
             "closed exact raw logical control and explicit transport declaration")
        if compressed:
            need(row["encoding"]=="gzip-base64-fixed" and
                 type(row["gzipBytes"]) is int and 18<=row["gzipBytes"]<=row["bytes"] and
                 re.fullmatch(r"[0-9a-f]{64}",row["gzipSHA256"]) and
                 type(row["gzipBase64"]) is str and
                 len(row["gzipBase64"])<=4*((row["gzipBytes"]+2)//3),
                 "only fixed core row2 and capsule row5 have bounded compressed transport")
            packed=base64.b64decode(row["gzipBase64"],validate=True)
            need(len(packed)==row["gzipBytes"] and
                 base64.b64encode(packed).decode("ascii")==row["gzipBase64"] and
                 hashlib.sha256(packed).hexdigest()==row["gzipSHA256"] and
                 packed[:10]==bytes((31,139,8,0,0,0,0,0,0,255)),
                 "exact whole compressed bytes and deterministic original header")
            check_time()
            decoder=zlib.decompressobj(31)
            raw=decoder.decompress(packed,row["bytes"]+1)
            need(decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
                 and len(raw)<=row["bytes"],"one bounded complete compressed member")
            raw+=decoder.flush(row["bytes"]+1-len(raw))
            need(len(raw)==row["bytes"] and
                 struct.unpack("<II",packed[-8:])==(zlib.crc32(raw)&0xffffffff,len(raw)),
                 "exact whole raw byte count plus gzip CRC and ISIZE")
            check_time()
        else:
            need(type(row["base64"]) is str and
                 len(row["base64"])<=4*((row["bytes"]+2)//3),
                 "unchanged bounded base64 transport for the other four controls")
            raw=base64.b64decode(row["base64"],validate=True)
            need(base64.b64encode(raw).decode("ascii")==row["base64"],
                 "canonical unchanged raw-control base64")
        need(len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"] and
             git_blob(raw)==row["gitBlob"],"embedded complete control bytes/SHA/Git")
        total+=len(raw)
        need(total<=OWN_CAP,"bounded decoded control sum")
        if row["name"] in PYTHON_NAMES:
            compile(raw,PREP+"/"+row["name"],"exec",dont_inherit=True)
        else:
            need(type(parse(raw)) is dict,"pinned JSON control is an object")
        decoded.append((row,raw))
    need(type(payload["totalBytes"]) is int and total==payload["totalBytes"]==EXPECTED_CONTROL_BYTES,
         "exact frozen six-control total")
    remaining=sum(rounded(row["bytes"]) for row,_raw in decoded)
    need(remaining+DIR_RESERVE+PARENT_RESERVE<=OWN_CAP,"whole pending allocation reservation")
    resources(remaining+DIR_RESERVE+PARENT_RESERVE,initial=True)
    need(absent(PREP),"pre-write preparation absence rechecked")
    CURRENT="exclusive preparation directory"
    parent=physical(PARENT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    root=None
    try:
        need(ident(os.fstat(parent))[:5]==FIXED_OWNERS[PARENT],"fixed open physical parent")
        os.mkdir(PREP.rsplit("/",1)[1],0o700,dir_fd=parent)
        CREATED.append(PREP)
        root=own_open(PREP.rsplit("/",1)[1],os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,
                      dir_fd=parent)
        os.fchown(root,0,0)
        os.fchmod(root,0o700)
        os.fsync(root)
        os.fsync(parent)
        PREP_OWNER=ident(os.fstat(root))[:5]
        need(PREP_OWNER[0]==FIXED_OWNERS[PARENT][0] and
             PREP_OWNER[2:]==[16832,0,0] and metadata(PREP)[:5]==PREP_OWNER,
             "actual new preparation owner")
        for row,raw in decoded:
            CURRENT="exclusive control "+row["name"]
            resources(remaining+PARENT_RESERVE)
            fd=None
            try:
                fd=own_open(row["name"],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,
                            0o600,dir_fd=root)
                CREATED.append(PREP+"/"+row["name"])
                os.fchown(fd,0,0)
                os.fchmod(fd,0o600)
                offset=0
                while offset<len(raw):
                    resources(remaining+PARENT_RESERVE)
                    wrote=os.write(fd,raw[offset:offset+65536])
                    need(wrote>0,"bounded source write progress")
                    offset+=wrote
                os.fsync(fd)
            finally:
                close(fd)
            os.fsync(root)
            got,record=whole(PREP+"/"+row["name"],INDIVIDUAL_CAP,row)
            need(got==raw and record["identity"][2:6]==[33152,0,0,1],
                 "new control exact raw/readback/full metadata")
            ROWS.append(record)
            remaining-=rounded(row["bytes"])
            resources(remaining+PARENT_RESERVE)
        need(remaining==0 and names(root)==sorted(NAMES),"exact final six names")
        os.fsync(root)
        os.fsync(parent)
    finally:
        close(root)
        close(parent)
    CURRENT="final six complete readbacks and resource floor"
    for wanted in ROWS:
        got,record=whole(wanted["path"],INDIVIDUAL_CAP,wanted)
        need(record==wanted,"every installed control whole bytes and eleven fields exact")
    fd=physical(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        need(names(fd)==sorted(NAMES),"final closed name set")
        root_metadata=ident(os.fstat(fd))
        need(root_metadata[:5]==PREP_OWNER and metadata(PREP)==root_metadata,
             "final preparation pathname full identity")
    finally:
        close(fd)
    final_resources=resources()
    need(metadata(own_path)==SELF_RECORD["identity"],"executed installer final eleven fields")
    need(custody()["allClosed"],"all input/output handles proved closed before qualified stdout")
    check_time()
    return {"schema":"pinkha-journal68-gnu-six-control-installation-v1",
            "status":"PASS_EXCLUSIVE_SIX_GNU_CONTROLS_SYNTAX_ONLY",
            "preparation":PREP,"preparationOwner":PREP_OWNER,
            "preparationIdentity":root_metadata,"names":sorted(NAMES),"files":ROWS,
            "source":SELF_RECORD,"created":CREATED,"payloadBytes":total,
            "payloadTransportSchema":"pinkha-journal68-gnu-six-control-payload-v3",
            "compressedTransportControlCount":2,
            "compressedCoreBytes":payload["rows"][2]["gzipBytes"],
            "compressedCapsuleBytes":payload["rows"][5]["gzipBytes"],
            "compileOnlyPythonCount":3,"parsedJSONCount":3,
            "childrenStarted":0,"compilerInvocations":0,"testEvents":0,
            "runtimeOutputRemainsAbsent":True,"allWholeBytesAndFull11Exact":True,
            "allFDsClosed":True,"descriptorCustody":custody(),
            "resourceLimits":LIMIT_OBSERVATIONS,
            "ownedAllocationBytes":final_resources["ownedAllocationBytes"],
            "initialResources":initial,"finalResources":final_resources,
            "runtimeGrant":False,"seconds":time.monotonic()-START}

def emit(value):
    raw=(json.dumps(value,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
    need(len(raw)<=32768,"bounded original installer stdout")
    check_time()
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
    check_time()

exit_code=1
os.umask(0o077)
for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGALRM):
    signal.signal(sig,stop)
signal.setitimer(signal.ITIMER_REAL,max(.001,ABSOLUTE-time.monotonic()))
try:
    preserve_inherited_limits()
    report=perform()
    DEADLINE=ABSOLUTE
    emit(report)
    exit_code=0
except BaseException as error:
    DEADLINE=ABSOLUTE
    cleanup()
    observed=custody()
    failure={"schema":"pinkha-journal68-gnu-six-control-installation-v1",
             "status":"FAIL_UNQUALIFIED_INSTALLATION","failure":(type(error).__name__+": "+str(error))[:2048],
             "phase":CURRENT[:512],"preparation":PREP,"preparationOwner":PREP_OWNER,
             "created":CREATED,"completeFiles":ROWS,"source":SELF_RECORD,
             "allFDsClosed":observed["allClosed"],"descriptorCustody":observed,
             "resourceLimits":LIMIT_OBSERVATIONS,
             "childrenStarted":0,"compilerInvocations":0,"testEvents":0,
             "runtimeGrant":False,"seconds":time.monotonic()-START}
    try:
        emit(failure)
    except BaseException:
        pass
finally:
    signal.setitimer(signal.ITIMER_REAL,0)
    cleanup()
    if not custody()["allClosed"]:
        exit_code=1
raise SystemExit(exit_code)
