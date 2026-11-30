#!/usr/bin/python3
"""Install the seventeen exact Journal838 controls; no target execution.
The two None literals are closed received-byte binding points, never defaults.
The supplied provider script is not a member of the preparation directory.
"""
import sys
sys.dont_write_bytecode = True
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
import time
import zlib

STATIC_PAYLOAD_JSON = None
BINDING_JSON = None
STATIC_MANIFEST = json.loads(r'''{"schema":"pinkha-journal838-static-controls-gzip-v1","rawBytes":2812546,"payload":{"gitBlob":"d60a55cf2b0c12e4d5b35ca1627f0a874778ea37","bytes":774718,"sha256":"daa2dc60d3eebb4f2dab7aace87df53c0ecff819386d849c8f13b4f7464f39b2"},"rows":[{"name":"journal_boundary.py","gitBlob":"3a646825a6687a17b7f7af60dcfbedfbebd03633","bytes":60715,"sha256":"809d2ee4eb12c051fe0bc28ed3b6f722aeb2728e4197ef21f7403b55465694dd","mode":384},{"name":"journal_test_exec.py","gitBlob":"c53d5e35df710d6c87a28ec18635431977d41caf","bytes":22177,"sha256":"f2f8d5d627e36855bce2c35885063ec633c9d46b2d9218aab29bf2a1b442d5ad","mode":384},{"name":"journal_prerequisites.py","gitBlob":"652116b7cbc9e8fda72ee962e879a2de4b4a279b","bytes":68920,"sha256":"9cc2530133850e7ef04e1101cae01892d9adf214a9895a7d2765ee27d4088bcc","mode":384},{"name":"gnu8_qualified_observation.py","gitBlob":"5dd382c5e3fe755847babc5703f64d70ed2c068a","bytes":82285,"sha256":"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816","mode":384},{"name":"gnu_inputs.py","gitBlob":"4af4a30eb1f1c915362c42ec07ebd9976f2f43d5","bytes":90030,"sha256":"49d224d2dad61d603648dc200d7e1e1ed123920e1e7ffbc88455a05750f00a05","mode":384},{"name":"journal_build_audit.py","gitBlob":"7f5dbed0d25329c0c429eadce1a91c2ff396c230","bytes":54459,"sha256":"2e196d8f64b1864e20f1c1edbabecf4e063321a920eeadbbee15b1bd7b250854","mode":384},{"name":"runtime-model.json","gitBlob":"53f2ffd182c30743121f781ba2b52464a81cfe63","bytes":1394120,"sha256":"a25f97a992bed7ff9e4923eeff2ff28e1c914bbfba99a8cc0f8c32c35f15ecf7","mode":384},{"name":"owned_commands.py","gitBlob":"e2155f395e5839ba0f8ed41e1057b9a228415f2c","bytes":9527,"sha256":"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56","mode":384},{"name":"capture-packet.json","gitBlob":"6665c7fce614671d727cdb73f9b5372387a89740","bytes":926704,"sha256":"aac8abedf8a85b6cfb6b3294a4864a67beaff8dd9bac3e483bcd276a5a0178a8","mode":384},{"name":"selection.json","gitBlob":"438b623ce14caf4f5803a4fd0dc92903fbe70c75","bytes":9788,"sha256":"dea71d0a02419c607ea6af32885d5bdf079d6c2625f2bc16b5283a3b17388fa1","mode":384},{"name":"cache-origin-original-job.json","gitBlob":"abfbcb566bc764de950249304e33004bf645df62","bytes":1031,"sha256":"e4170ebc7567a4d53ea3ba7ec00e5a2817dcb7dad6411be506e809f7dae5edcf","mode":384},{"name":"cache-origin-qualification.json","gitBlob":"75d8b8367a56a38ad852c597298b825542a0235b","bytes":9397,"sha256":"7b65ca5b8d011c920f7b8c0a8c14b2fedac0e04dbfef67d70ad9e5875bb64acb","mode":384},{"name":"qualify_journal68.py","gitBlob":"c44d2b1da373720daa6bbb7836fc7227f3d7159a","bytes":83393,"sha256":"1e85399c3a568a4f74751f878bb08d94d0dfc8ebb8e9fff3a51aa4de53cc4a08","mode":384}]}''')
PREP = "/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1"
PARENT = "/mnt/development/projects/evidence"
PARENT_OWNER = ["2064","28196","17917","1001","1002"]
OUTPUT = "/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-attempt1"
BUILD = "/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1"
DYNAMIC_NAMES = ["runtime-inputs.json","capture-original-tool.json",
                 "capture-qualification.json","gnu-original-job.json"]
NAMES = [r["name"] for r in STATIC_MANIFEST["rows"]] + DYNAMIC_NAMES
SOURCE_CAP, OWN_CAP, INDIVIDUAL_CAP = 1048576,33554432,2097152
ROOT_LIVE, DEV_LIVE, DEV_INITIAL = 1073741824,536870912,654311424
MEM_INITIAL, MEM_LIVE = 1409286144,402653184
MAX_RSS, MAX_AS = 134217728,268435456
DIR_RESERVE, PARENT_RESERVE = 65536,65536
READ_CAP, OP_CAP = 16777216,20000
START = time.monotonic()
DEADLINE, ABSOLUTE = START+18.0,START+20.0
CAPTURE_CUSTODY = {"failed":False,"records":[[None,False,None] for _ in range(24)]}
OWNED_SIGNALS = {signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
SCANNER = None
CLOSE_ERRORS = []
LIMIT_OBSERVATIONS = []
CREATED = []
CREATION_ATTEMPTS = [{"path":PREP,"attempted":False,"confirmed":False}] + [
    {"path":PREP+"/"+name,"attempted":False,"confirmed":False} for name in NAMES]
ROWS = []
PREP_OWNER = None
SELF_RECORD = None
PHASE = "before binding or source admission"
READ_REQUESTS = 0
OPERATIONS = 0

def demand(ok, message):
    if not ok:
        raise RuntimeError(message)

def identity(st):
    return [str(v) for v in (st.st_dev, st.st_ino, st.st_mode, st.st_uid,
            st.st_gid, st.st_nlink, st.st_size, st.st_blocks,
            st.st_atime_ns, st.st_mtime_ns, st.st_ctime_ns)]

def custody_error(label, error):
    CAPTURE_CUSTODY['failed'] = True
    if len(CLOSE_ERRORS) < 48:
        CLOSE_ERRORS.append(label + ": " + type(error).__name__ + ": " + str(error)[:160])

def custody():
    held = [r for r in CAPTURE_CUSTODY['records'] if r[0] is not None]
    return {"ownedDescriptors":len(held),"ownedScanners":int(SCANNER is not None),
        "uncertainDescriptors":[r[0] for r in held if r[1]],
        "uncertainScannerClose":SCANNER is not None and SCANNER["uncertainClose"],
        "failed":CAPTURE_CUSTODY['failed'],"closeErrors":list(CLOSE_ERRORS),
        "allClosed":not held and SCANNER is None and
            not CAPTURE_CUSTODY['failed'] and not CLOSE_ERRORS}

def open_owned(path, flags, dir_fd=None, mode=0o777):
    check()
    demand(not CAPTURE_CUSTODY['failed'], "no acquisition after capture custody failure")
    record = None
    try:
        demand(sum(r[0] is not None for r in CAPTURE_CUSTODY['records']) +
               int(SCANNER is not None) < 24, "owned descriptor and scanner bound")
        for candidate in CAPTURE_CUSTODY['records']:
            if candidate[0] is None:
                record = candidate
                break
        demand(record is not None, "preallocated capture descriptor record")
        record[1] = False
        record[2] = None
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            record[0] = os.open(path, flags | os.O_CLOEXEC, mode, dir_fd=dir_fd)
            os.set_inheritable(record[0], False)
            return record[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        custody_error("owned acquisition", error)
        raise

def close_owned(fd):
    record = None
    try:
        for candidate in CAPTURE_CUSTODY['records']:
            if candidate[0] is not None and candidate[0] == fd:
                record = candidate
                break
        demand(record is not None, "only a registered capture descriptor is closed")
        demand(not record[1], "never retry an uncertain numeric descriptor")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            record[1] = True
            os.close(fd)
            record[0] = None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        if record is not None and record[2] is None:
            record[2] = error
        custody_error("owned descriptor", error)
        raise

def close_scanner():
    global SCANNER
    if SCANNER is None:
        return
    try:
        demand(not SCANNER["uncertainClose"], "never retry an uncertain iterator")
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            SCANNER["uncertainClose"] = True
            SCANNER["iterator"].close()
            SCANNER = None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        custody_error("owned scanner", error)
        raise

def cleanup_owned(fds=None):
    first_error = None
    previous = None
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        if fds is None and SCANNER is not None and not SCANNER["uncertainClose"]:
            try:
                close_scanner()
            except BaseException as error:
                first_error = error
        for record in reversed(CAPTURE_CUSTODY['records']):
            fd = record[0]
            if fd is None or (fds is not None and fd not in fds):
                continue
            if record[1]:
                if first_error is None:
                    first_error = RuntimeError("uncertain descriptor retained without retry")
                continue
            try:
                close_owned(fd)
            except BaseException as error:
                if first_error is None:
                    first_error = error
    except BaseException as error:
        if first_error is None:
            first_error = error
    finally:
        if previous is not None:
            try:
                signal.pthread_sigmask(signal.SIG_SETMASK, previous)
            except BaseException as error:
                if first_error is None:
                    first_error = error
    if first_error is not None:
        custody_error("independent cleanup", first_error)
        raise RuntimeError("capture cleanup failed; retained custody " + repr(custody())) from first_error

def scan_names(fd, limit):
    global SCANNER
    check()
    demand(not CAPTURE_CUSTODY['failed'] and SCANNER is None and
           sum(r[0] is not None for r in CAPTURE_CUSTODY['records']) < 24,
           "one scanner within the original combined handle bound")
    entry = {"iterator":None,"uncertainClose":False}
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, OWNED_SIGNALS)
        try:
            SCANNER = entry
            try:
                entry["iterator"] = os.scandir(fd)
            except BaseException:
                SCANNER = None
                raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
    except BaseException as error:
        custody_error("scanner acquisition", error)
        raise
    found = []
    try:
        for item in entry["iterator"]:
            check()
            demand(len(found) < limit, "fixed name bound before collection")
            found.append(item.name)
    finally:
        close_scanner()
    return found

def check():
    global OPERATIONS
    OPERATIONS += 1
    demand(OPERATIONS<=OP_CAP and time.monotonic()<DEADLINE and
           time.monotonic()<ABSOLUTE,"bounded installation work and absolute deadline")
    demand(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<=MAX_RSS,
           "unchanged Journal parent RSS ceiling")

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=True).encode("ascii")

def unique(pairs):
    result={}
    for key,value in pairs:
        demand(key not in result,"duplicate JSON key")
        result[key]=value
    return result

def parse(raw):
    def bad(value):
        raise RuntimeError("nonfinite JSON token "+value)
    return json.loads(raw.decode("utf-8"),object_pairs_hook=unique,parse_constant=bad)

def git_blob(raw):
    return hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()

def raw_pin(raw):
    return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"gitBlob":git_blob(raw)}

def exact(raw,pin):
    demand(type(raw) is bytes and raw_pin(raw)==
           {k:pin[k] for k in ("bytes","sha256","gitBlob")},"whole immutable bytes/SHA/Git")

def preserve_inherited_limits():
    specs=(("AS",resource.RLIMIT_AS,MAX_AS,MAX_AS),
           ("CPU",resource.RLIMIT_CPU,15,18),
           ("NOFILE",resource.RLIMIT_NOFILE,32,32),
           ("FSIZE",resource.RLIMIT_FSIZE,INDIVIDUAL_CAP,INDIVIDUAL_CAP),
           ("CORE",resource.RLIMIT_CORE,0,0))
    for name,kind,soft_cap,hard_cap in specs:
        before=resource.getrlimit(kind)
        demand(all(type(v) is int and (v>=0 or v==resource.RLIM_INFINITY)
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
        demand(actual==pair,"exact inherited non-raising limit readback")

def physical(path,flags):
    demand(type(path) is str and path.startswith("/") and str(PurePosixPath(path))==path
           and ".." not in path.split("/") and "\\" not in path,"canonical physical path")
    scope=[r for r in CAPTURE_CUSTODY["records"] if r[0] is None]
    try:
        fd=open_owned("/",os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW)
        before=identity(os.stat("/",follow_symlinks=False))
        demand(identity(os.fstat(fd))==before,"physical root open/name equality")
        if path=="/":
            if flags==os.O_PATH:
                return fd
            result=open_owned("/",flags|os.O_NOFOLLOW)
            demand(identity(os.fstat(result))==before==identity(os.stat("/",follow_symlinks=False)),
                   "physical root final descriptor/name equality")
            close_owned(fd)
            return result
        parts=path.split("/")[1:]
        for index,name in enumerate(parts):
            check()
            before=identity(os.stat(name,dir_fd=fd,follow_symlinks=False))
            final=index==len(parts)-1
            selected=flags if final else os.O_PATH|os.O_DIRECTORY
            demand(final or stat.S_ISDIR(int(before[2])),"ordinary physical ancestor")
            nxt=open_owned(name,selected|os.O_NOFOLLOW,fd)
            demand(identity(os.fstat(nxt))==before==
                   identity(os.stat(name,dir_fd=fd,follow_symlinks=False)),
                   "physical before/open/name full11 equality")
            close_owned(fd)
            fd=nxt
        return fd
    except BaseException:
        cleanup_owned(tuple(r[0] for r in scope if r[0] is not None))
        raise

def metadata(path):
    fd=physical(path,os.O_PATH)
    try:
        check()
        return identity(os.fstat(fd))
    finally:
        cleanup_owned((fd,))

def absent(path):
    parent,name=path.rsplit("/",1)
    fd=physical(parent or "/",os.O_PATH|os.O_DIRECTORY)
    try:
        check()
        try:
            os.stat(name,dir_fd=fd,follow_symlinks=False)
        except FileNotFoundError:
            return True
        return False
    finally:
        cleanup_owned((fd,))

def request_read(fd,size):
    global READ_REQUESTS
    check()
    demand(type(size) is int and 0<size<=65536 and READ_REQUESTS+size<=READ_CAP,
           "prospective installed-control read allowance")
    READ_REQUESTS+=size
    return os.read(fd,size)

def whole(path,maximum,pin=None):
    check()
    before=metadata(path)
    demand(stat.S_ISREG(int(before[2])) and before[5]=="1" and
           0<int(before[6])<=maximum,"bounded ordinary source/control")
    if pin is not None:
        demand(int(before[6])==pin["bytes"],"exact declared source/control size")
    fd=physical(path,os.O_RDONLY|os.O_NOATIME)
    try:
        demand(identity(os.fstat(fd))==before,"whole source/control opened full11")
        parts=[]
        remaining=int(before[6])
        while remaining:
            body=request_read(fd,min(65536,remaining))
            demand(body and len(body)<=remaining,"whole source/control short or oversized read")
            parts.append(body)
            remaining-=len(body)
        demand(request_read(fd,1)==b"","separate charged EOF guard")
        raw=b"".join(parts)
        demand(identity(os.fstat(fd))==before==metadata(path),"whole NOATIME full11/name lifetime")
        if pin is not None:
            exact(raw,pin)
        return raw,{"path":path,**raw_pin(raw),"metadata11":before}
    finally:
        cleanup_owned((fd,))

def memory_available():
    fd=open_owned("/proc/meminfo",os.O_RDONLY|os.O_NOFOLLOW)
    try:
        chunks=[]
        total=0
        while True:
            part=request_read(fd,min(4096,65537-total))
            if not part:
                break
            total+=len(part)
            demand(total<=65536,"bounded self-only MemAvailable observation")
            chunks.append(part)
        rows=[line for line in b"".join(chunks).splitlines() if line.startswith(b"MemAvailable:")]
        demand(len(rows)==1,"one MemAvailable field")
        fields=rows[0].split()
        demand(len(fields)==3 and fields[1].isdigit() and fields[2]==b"kB","MemAvailable units")
        return int(fields[1])*1024
    finally:
        cleanup_owned((fd,))

def charged():
    if PREP_OWNER is None:
        return 0
    fd=physical(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        root=identity(os.fstat(fd))
        demand(root[:5]==PREP_OWNER,"same exclusive preparation owner")
        names=scan_names(fd,17)
        created={p.rsplit("/",1)[1] for p in CREATED if p!=PREP}
        demand(len(names)==len(set(names)) and set(names)==created and set(names)<=set(NAMES),
               "closed already-created preparation membership")
        directory=max(int(root[6]),int(root[7])*512,4096)
        demand(directory<=DIR_RESERVE,"bounded private directory allocation")
        total=directory
        for name in names:
            check()
            st=os.stat(name,dir_fd=fd,follow_symlinks=False)
            demand(stat.S_ISREG(st.st_mode) and st.st_mode==33152 and
                   st.st_uid==st.st_gid==0 and st.st_nlink==1,"ordinary private installed member")
            total+=max(st.st_size,st.st_blocks*512)
        demand(total<=OWN_CAP,"unchanged 32-MiB Journal source allocation category")
        return total
    finally:
        cleanup_owned((fd,))

def resources(reserve=0,initial=False):
    check()
    demand(type(reserve) is int and 0<=reserve<=OWN_CAP,"bounded prospective allocation")
    demand(metadata(PARENT)[:5]==PARENT_OWNER,"fixed physical DEV evidence parent")
    root=os.statvfs("/")
    dev=os.statvfs("/mnt/development")
    mem=memory_available()
    used=charged()
    root_free=root.f_bavail*root.f_frsize
    dev_free=dev.f_bavail*dev.f_frsize
    demand(root_free>=ROOT_LIVE,"unchanged Journal ROOT floor")
    demand(dev_free>=DEV_LIVE+reserve and
           (not initial or dev_free>=DEV_INITIAL),"unchanged Journal DEV admission/live reservation")
    demand(mem>=(MEM_INITIAL if initial else MEM_LIVE),"unchanged Journal memory floors")
    demand(used+reserve<=OWN_CAP,"current plus remaining source allocation bound")
    return {"rootFreeBytes":root_free,"developmentFreeBytes":dev_free,
            "MemAvailableBytes":mem,"sourceChargedBytes":used,"remainingReservationBytes":reserve,
            "parentRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}

def inflate_row(row,maximum):
    check()
    demand(type(row) is dict and set(row)=={"name","bytes","sha256","gitBlob","mode",
           "gzipBytes","gzipSHA256","gzipBase64"} and type(row["name"]) is str and
           row["mode"]==384 and type(row["bytes"]) is int and 0<row["bytes"]<=maximum and
           type(row["gzipBytes"]) is int and 0<row["gzipBytes"]<=SOURCE_CAP and
           type(row["gzipBase64"]) is str and
           len(row["gzipBase64"])==4*((row["gzipBytes"]+2)//3),"closed bounded compressed control row")
    compressed=base64.b64decode(row["gzipBase64"],validate=True)
    demand(len(compressed)==row["gzipBytes"] and
           base64.b64encode(compressed).decode("ascii")==row["gzipBase64"] and
           hashlib.sha256(compressed).hexdigest()==row["gzipSHA256"],"whole canonical gzip transport")
    demand(compressed[:10]==b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff" and len(compressed)>=18,
           "fixed deterministic gzip header")
    decoder=zlib.decompressobj(-zlib.MAX_WBITS)
    raw=decoder.decompress(compressed[10:-8],row["bytes"]+1)
    demand(len(raw)==row["bytes"] and decoder.eof and not decoder.unused_data and
           not decoder.unconsumed_tail and
           struct.unpack("<II",compressed[-8:])==(zlib.crc32(raw)&0xffffffff,len(raw)),
           "one exact bounded gzip member/CRC/ISIZE")
    exact(raw,row)
    return raw

def decoded_controls():
    demand(type(STATIC_PAYLOAD_JSON) is str and type(BINDING_JSON) is str,
           "both immutable received binding literals are mandatory")
    raw=STATIC_PAYLOAD_JSON.encode("ascii")
    exact(raw,STATIC_MANIFEST["payload"])
    payload=parse(raw)
    demand(type(payload) is dict and set(payload)=={"schema","rows","rawBytes"} and
           payload["schema"]==STATIC_MANIFEST["schema"] and
           len(payload["rows"])==13 and payload["rawBytes"]==STATIC_MANIFEST["rawBytes"],
           "closed exact thirteen static controls")
    binding_raw=BINDING_JSON.encode("ascii")
    demand(len(binding_raw)<=SOURCE_CAP,"bounded separately frozen original-result binding")
    binding=parse(binding_raw)
    demand(type(binding) is dict and set(binding)=={"schema","rows","runtimeInputPin",
           "captureOriginal","captureQualification","gnuOriginal","expectedCapture","expectedGNU",
           "requiresPhysicalPrerequisiteAdmission"} and
           binding["schema"]=="pinkha-journal838-physical-four-dynamic-controls-v1" and
           binding["requiresPhysicalPrerequisiteAdmission"] is True and
           type(binding["rows"]) is list and len(binding["rows"])==4,
           "closed four genuine dynamic controls")
    decoded=[]
    for expected,row in zip(STATIC_MANIFEST["rows"],payload["rows"]):
        demand({k:row[k] for k in expected}==expected,"literal exact current static control")
        decoded.append((row,inflate_row(row,INDIVIDUAL_CAP)))
    for name,row in zip(DYNAMIC_NAMES,binding["rows"]):
        demand(row["name"]==name,"fixed dynamic member order")
        decoded.append((row,inflate_row(row,65536)))
    demand(len(decoded)==17 and [r["name"] for r,_ in decoded]==NAMES,
           "exact complete seventeen-member preparation")
    raw_by_name={row["name"]:raw for row,raw in decoded}
    inputs=parse(raw_by_name["runtime-inputs.json"])
    demand(type(inputs) is dict and set(inputs)=={"schema","capture","gnu"} and
           inputs["schema"]=="pinkha-journal68-sdk838-gnu8-runtime-inputs-v2" and
           set(inputs["capture"])=={"originalTool","expectedOriginal","qualification"} and
           set(inputs["gnu"])=={"originalJob","expectedJob","terminalCandidate","observation"},
           "exact physical prerequisite API")
    expected_pins={}
    for name in DYNAMIC_NAMES:
        body=raw_by_name[name]
        expected_pins[name]={"path":PREP+"/"+name,"bytes":len(body),
                             "sha256":hashlib.sha256(body).hexdigest()}
    demand(binding["runtimeInputPin"]==expected_pins["runtime-inputs.json"] and
           binding["captureOriginal"]==inputs["capture"]["originalTool"]==
               expected_pins["capture-original-tool.json"] and
           binding["captureQualification"]==inputs["capture"]["qualification"]==
               expected_pins["capture-qualification.json"] and
           binding["gnuOriginal"]==inputs["gnu"]["originalJob"]==
               expected_pins["gnu-original-job.json"] and
           binding["expectedCapture"]==inputs["capture"]["expectedOriginal"] and
           binding["expectedGNU"]==inputs["gnu"]["expectedJob"],
           "whole original bytes and exact runtime manifest pin join")
    total=sum(len(raw) for _,raw in decoded)
    demand(total<=3074690 and total<=OWN_CAP,"current exact static sum plus four64KiB maxima")
    python_count=0
    for row,raw in decoded:
        check()
        if row["name"].endswith(".py"):
            compile(raw,PREP+"/"+row["name"],"exec",dont_inherit=True)
            python_count+=1
        else:
            demand(type(parse(raw)) is dict,"closed JSON control object")
    demand(python_count==8,"eight current Python bodies syntax only")
    return decoded,binding,total

def rounded(size):
    return ((size+4095)//4096)*4096

def perform():
    global PHASE,PREP_OWNER,SELF_RECORD
    demand(sys.platform=="linux" and os.uname().machine=="aarch64" and
           os.uname().nodename=="torah-social" and os.getuid()==os.geteuid()==0 and
           os.getgid()==os.getegid()==0,
           "fixed existing-root Oracle Linux aarch64 installer")
    demand(len(sys.argv)==7 and sys.argv[1::2]==
           ["--source-bytes","--source-sha256","--source-git-blob"] and
           re.fullmatch("[1-9][0-9]{0,6}",sys.argv[2]) and int(sys.argv[2])<=SOURCE_CAP and
           re.fullmatch("[0-9a-f]{64}",sys.argv[4]) and re.fullmatch("[0-9a-f]{40}",sys.argv[6]),
           "closed mandatory immutable installer source tuple")
    own_path=os.path.abspath(__file__)
    demand(PurePosixPath(own_path).name=="install_journal838_controls.py","fixed installer basename")
    demand(absent(PREP) and absent(OUTPUT) and absent(BUILD),"fresh preparation/runtime roots only")
    initial=resources(initial=True)
    self_raw,SELF_RECORD=whole(own_path,SOURCE_CAP,
        {"bytes":int(sys.argv[2]),"sha256":sys.argv[4],"gitBlob":sys.argv[6]})
    del self_raw
    PHASE="complete static and genuine-original binding before any target write"
    decoded,binding,total=decoded_controls()
    remaining=sum(rounded(row["bytes"]) for row,_ in decoded)
    demand(remaining+DIR_RESERVE+PARENT_RESERVE<=OWN_CAP,"whole prospective source allocation")
    resources(remaining+DIR_RESERVE+PARENT_RESERVE,initial=True)
    PHASE="exclusive preparation creation"
    parent=physical(PARENT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    directory=None
    try:
        demand(identity(os.fstat(parent))[:5]==PARENT_OWNER,"exact evidence parent FD")
        name=PREP.rsplit("/",1)[1]
        check()
        try:
            os.stat(name,dir_fd=parent,follow_symlinks=False)
        except FileNotFoundError:
            pass
        else:
            raise RuntimeError("preparation exists before exclusive mkdir")
        CREATION_ATTEMPTS[0]["attempted"]=True
        os.mkdir(name,0o700,dir_fd=parent)
        CREATION_ATTEMPTS[0]["confirmed"]=True
        CREATED.append(PREP)
        named=identity(os.stat(name,dir_fd=parent,follow_symlinks=False))
        demand(stat.S_ISDIR(int(named[2])) and named[0]=="2064" and named[3:5]==["0",PARENT_OWNER[4]],
               "newly named private preparation before normalization")
        directory=open_owned(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,parent)
        demand(identity(os.fstat(directory))==named==
               identity(os.stat(name,dir_fd=parent,follow_symlinks=False)),
               "pre-normalization named/opened preparation equality")
        check()
        os.fchown(directory,0,0)
        os.fchmod(directory,0o700)
        normalized=identity(os.fstat(directory))
        demand(normalized[:2]==named[:2] and normalized[2:5]==["16832","0","0"] and
               normalized==identity(os.stat(name,dir_fd=parent,follow_symlinks=False)),
               "same actual inode/name after intentional normalization")
        PREP_OWNER=normalized[:5]
        os.fsync(directory)
        os.fsync(parent)
        for file_index,(row,raw) in enumerate(decoded,1):
            PHASE="exclusive control "+row["name"]
            resources(remaining+PARENT_RESERVE)
            fd=None
            try:
                CREATION_ATTEMPTS[file_index]["attempted"]=True
                fd=open_owned(row["name"],os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,
                              directory,0o600)
                CREATION_ATTEMPTS[file_index]["confirmed"]=True
                CREATED.append(PREP+"/"+row["name"])
                before=identity(os.fstat(fd))
                demand(before==identity(os.stat(row["name"],dir_fd=directory,follow_symlinks=False))
                       and before[0]=="2064" and before[2:7]==["33152","0","0","1","0"],
                       "new private empty file descriptor/name before first write")
                offset=0
                while offset<len(raw):
                    resources(remaining+PARENT_RESERVE)
                    wrote=os.write(fd,raw[offset:offset+65536])
                    demand(type(wrote) is int and 0<wrote<=len(raw)-offset,"positive bounded write")
                    offset+=wrote
                os.fsync(fd)
                after=identity(os.fstat(fd))
                demand(after[:6]==before[:6] and int(after[6])==len(raw) and
                       after==identity(os.stat(row["name"],dir_fd=directory,follow_symlinks=False)),
                       "same created file inode/name after complete write")
            finally:
                if fd is not None:
                    cleanup_owned((fd,))
            os.fsync(directory)
            got,record=whole(PREP+"/"+row["name"],INDIVIDUAL_CAP,row)
            demand(got==raw and record["metadata11"][2:6]==["33152","0","0","1"],
                   "complete original installed control readback")
            ROWS.append(record)
            remaining-=rounded(row["bytes"])
            resources(remaining+PARENT_RESERVE)
        demand(remaining==0 and sorted(scan_names(directory,17))==sorted(NAMES),
               "exact final seventeen preparation names")
        os.fsync(directory)
        os.fsync(parent)
    finally:
        cleanup_owned(tuple(fd for fd in (directory,parent) if fd is not None))
    PHASE="complete final original source/control lifetime readback"
    for expected in ROWS:
        got,current=whole(expected["path"],INDIVIDUAL_CAP,expected)
        demand(current==expected,"all installed bytes and full11 remain exact")
    fd=physical(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        root_metadata=identity(os.fstat(fd))
        demand(root_metadata[:5]==PREP_OWNER and sorted(scan_names(fd,17))==sorted(NAMES) and
               root_metadata==identity(os.fstat(fd))==metadata(PREP),
               "complete final preparation membership and full11")
    finally:
        cleanup_owned((fd,))
    final=resources()
    demand(absent(OUTPUT) and absent(BUILD),"installer created no runtime root")
    demand(metadata(own_path)==SELF_RECORD["metadata11"],"installer source final full11")
    demand(custody()["allClosed"],"positive source/output custody before terminal report")
    return {"schema":"pinkha-journal838-seventeen-control-installation-v1",
        "status":"PASS_EXCLUSIVE_JOURNAL838_CONTROLS_SYNTAX_ONLY",
        "source":SELF_RECORD,"staticPayload":STATIC_MANIFEST["payload"],
        "binding":raw_pin(BINDING_JSON.encode("ascii")),"runtimeInputPin":binding["runtimeInputPin"],
        "preparation":PREP,"preparationOwner":PREP_OWNER,"preparationMetadata11":root_metadata,
        "files":ROWS,"names":sorted(NAMES),"created":CREATED,
        "creationAttempts":CREATION_ATTEMPTS,"rawControlBytes":total,
        "sourceChargedBytes":final["sourceChargedBytes"],"compileOnlyPythonCount":8,
        "parsedJSONCount":9,"allWholeBytesAndFull11Exact":True,"descriptorCustody":custody(),
        "resourceLimits":LIMIT_OBSERVATIONS,"initialResources":initial,"finalResources":final,
        "readRequests":READ_REQUESTS,"operations":OPERATIONS,
        "runtimeRootsRemainAbsent":True,"children":0,"compilerInvocations":0,"testEvents":0,
        "runtimeOrTestAcceptance":False,"seconds":time.monotonic()-START}

def emit(value,success):
    raw=canonical(value)+b"\n"
    demand(len(raw)<=65536,"bounded complete installer terminal frame")
    if success:
        check()
    sys.stdout.buffer.write(raw)
    sys.stdout.buffer.flush()
    if success:
        check()

def interrupted(number,_frame):
    raise RuntimeError("bounded source installer interrupted by "+str(number))

def main():
    global DEADLINE
    exit_code=1
    previous={}
    timer_owned=False
    try:
        demand(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"no borrowed active real timer")
        for sig in OWNED_SIGNALS:
            previous[sig]=signal.getsignal(sig)
            signal.signal(sig,interrupted)
        timer_owned=True
        signal.setitimer(signal.ITIMER_REAL,max(.001,ABSOLUTE-time.monotonic()))
        os.umask(0o077)
        preserve_inherited_limits()
        report=perform()
        DEADLINE=ABSOLUTE
        emit(report,True)
        exit_code=0
    except BaseException as error:
        DEADLINE=ABSOLUTE
        try:
            cleanup_owned()
        except BaseException:
            pass
        failure={"schema":"pinkha-journal838-seventeen-control-installation-v1",
            "status":"FAIL_UNQUALIFIED_INSTALLATION","phase":PHASE,
            "failure":(type(error).__name__+": "+str(error))[:2048],
            "source":SELF_RECORD,"preparation":PREP,"preparationOwner":PREP_OWNER,
            "created":CREATED,"creationAttempts":CREATION_ATTEMPTS,
            "completeFiles":ROWS,"descriptorCustody":custody(),
            "resourceLimits":LIMIT_OBSERVATIONS,"children":0,"compilerInvocations":0,
            "testEvents":0,"runtimeOrTestAcceptance":False}
        try:
            emit(failure,False)
        except BaseException:
            pass
    finally:
        try:
            cleanup_owned()
        except BaseException as error:
            custody_error("final owned cleanup",error)
        if timer_owned:
            try:
                signal.setitimer(signal.ITIMER_REAL,0)
            except BaseException as error:
                custody_error("owned timer restoration",error)
        for sig,handler in previous.items():
            try:
                signal.signal(sig,handler)
            except BaseException as error:
                custody_error("signal handler restoration",error)
        if not custody()["allClosed"]:
            exit_code=1
    return exit_code

if __name__=="__main__":
    raise SystemExit(main())
