#!/usr/bin/env python3
# Two separately pinned fixed-offset reads of one already-created evidence gzip.
import sys
sys.dont_write_bytecode = True
import base64
import hashlib
import json
import os
import resource
import signal
import stat
import time

OFFSET = 49152
CHUNK = 49152
TOTAL = 83919
WHOLE_SHA256 = "bc9ee1d43544674ca041e220b05e8f1d79b7b74732166049810592d79d4e4a2c"
RAW_BYTES = 352443
RAW_SHA256 = "116589fbe7f4990eb329aaeaab4a04b8f8da4f3f37c5f88af05ca414ef5c21be"
ROOT_PATH = "/var/lib/pinkha-c-journal68-input-delta-20261129-capture1"
FILE_NAME = "inputs.json.gz"
FILE_PATH = ROOT_PATH + "/" + FILE_NAME
ROOT_META = ["2049","2897599","16832","0","0","2","4096","8","1795931718910265705","1795931718911647113","1795931718911647113"]
FILE_META = ["2049","2897600","33152","0","0","1","83919","168","1795931718911265711","1795931718911647113","1795931718911647113"]
PARENT_OWNER = ["2049","83657","16877","0","0"]
FIELDS = ["dev","ino","mode","uid","gid","nlink","size","blocks","atime_ns","mtime_ns","ctime_ns"]
MAX_WIRE = 100 * 1024
START = None
DEADLINE = None
FDS = set()
CLOSE_ERRORS = []

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def meta(st):
    return [str(x) for x in (st.st_dev,st.st_ino,st.st_mode,st.st_uid,
        st.st_gid,st.st_nlink,st.st_size,st.st_blocks,
        st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns)]

def check():
    need(time.monotonic() < DEADLINE, "10-second retrieval work deadline")
    need(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 <= 64 * 1024 * 1024,
         "64-MiB retrieval RSS bound")

def alarm(signum, frame):
    raise TimeoutError("15-second retrieval outer alarm")

def opened(path, flags, parent=None):
    check()
    need(len(FDS) < 8, "eight-owned-descriptor bound")
    fd = os.open(path, flags, dir_fd=parent)
    FDS.add(fd)
    return fd

def closed(fd):
    if fd in FDS:
        try:
            os.close(fd)
        except BaseException as exc:
            CLOSE_ERRORS.append(type(exc).__name__ + ": " + str(exc)[:160])
        finally:
            FDS.discard(fd)

def observations():
    r = os.statvfs("/")
    d = os.statvfs("/mnt/development")
    return {"rootFreeBytes":r.f_bavail*r.f_frsize,
            "developmentFreeBytes":d.f_bavail*d.f_frsize,
            "parentMaxRSSBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024}

def main():
    global START, DEADLINE
    START = time.monotonic()
    DEADLINE = START + 10.0
    signal.signal(signal.SIGALRM, alarm)
    signal.setitimer(signal.ITIMER_REAL, 15.0)
    resource.setrlimit(resource.RLIMIT_AS, (128*1024*1024,128*1024*1024))
    resource.setrlimit(resource.RLIMIT_CPU, (8,10))
    resource.setrlimit(resource.RLIMIT_NOFILE, (16,16))
    resource.setrlimit(resource.RLIMIT_FSIZE, (0,0))
    result = {"schema":"pinkha-c-journal68-fixed-gzip-chunk-v1",
        "status":"FAIL_CHUNK_UNQUALIFIED","offset":OFFSET,"chunkLimit":CHUNK,
        "path":FILE_PATH,"expectedWholeBytes":TOTAL,"expectedWholeSHA256":WHOLE_SHA256,
        "expectedRawBytes":RAW_BYTES,"expectedRawSHA256":RAW_SHA256,
        "metadata11Fields":FIELDS,"expectedFileMetadata11":FILE_META,
        "expectedRootMetadata11":ROOT_META,"bytesRead":0,
        "wholeHashVerifiedHere":False,"runtimeAdmission":False,
        "targetWrites":0,"children":0,"compilerInvocations":0,"testMethodsExecuted":0}
    success = False
    data = bytearray()
    try:
        check()
        need(sys.platform=="linux" and os.uname().nodename=="torah-social",
             "fixed Oracle host")
        need(os.geteuid()==0, "NOATIME reader owner")
        need(OFFSET in (0,49152), "only the two fixed offsets")
        need(TOTAL==83919 and CHUNK==49152 and OFFSET<TOTAL, "fixed finite slice")
        result["resourcesBefore"] = observations()
        flags = os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
        before = meta(os.stat("/",follow_symlinks=False))
        current = opened("/",flags)
        need(meta(os.fstat(current))==before,"root ancestor before/open")
        chain = [{"path":"/","name":None,"parent":None,"fd":current,"before":before}]
        built = ""
        for name in ("var","lib","pinkha-c-journal68-input-delta-20261129-capture1"):
            check()
            before = meta(os.stat(name,dir_fd=current,follow_symlinks=False))
            need(stat.S_ISDIR(int(before[2])) and before[0]=="2049",
                 "no symlink or cross-device ancestor")
            child = opened(name,flags,current)
            need(meta(os.fstat(child))==before,"ancestor before/open full11")
            built += "/" + name
            if built=="/var/lib":
                need(before[:5]==PARENT_OWNER,"fixed /var/lib owner")
            if built==ROOT_PATH:
                need(before==ROOT_META,"exact existing capture root full11")
            chain.append({"path":built,"name":name,"parent":current,"fd":child,"before":before})
            current = child
        before = meta(os.stat(FILE_NAME,dir_fd=current,follow_symlinks=False))
        need(before==FILE_META and stat.S_ISREG(int(before[2])) and before[5]=="1",
             "exact regular nlink1 gzip before read")
        fd = opened(FILE_NAME,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,current)
        at_open = meta(os.fstat(fd))
        need(at_open==FILE_META,"gzip open full11")
        wanted = min(CHUNK,TOTAL-OFFSET)
        while len(data)<wanted:
            check()
            part = os.pread(fd,min(16384,wanted-len(data)),OFFSET+len(data))
            need(bool(part),"unexpected short gzip range")
            data.extend(part)
            result["bytesRead"] = len(data)
        need(len(data)==wanted,"complete exact requested range")
        at_after = meta(os.fstat(fd))
        need(at_after==FILE_META,"gzip after read full11")
        path_after = meta(os.stat(FILE_NAME,dir_fd=current,follow_symlinks=False))
        need(path_after==FILE_META,"gzip after path full11")
        eof = False
        if OFFSET+wanted==TOTAL:
            need(os.pread(fd,1,TOTAL)==b"","exact final range EOF")
            eof = True
        ancestor_rows=[]
        for row in chain:
            check()
            now = meta(os.fstat(row["fd"]))
            path_now = meta(os.stat(row["name"],dir_fd=row["parent"],follow_symlinks=False)) if row["parent"] is not None else meta(os.stat("/",follow_symlinks=False))
            need(now[:5]==row["before"][:5] and path_now[:5]==row["before"][:5],
                 "ancestor path/descriptor owner changed")
            if row["path"]==ROOT_PATH:
                need(now==ROOT_META and path_now==ROOT_META,"capture root final full11")
            ancestor_rows.append({"path":row["path"],"beforeOpenMetadata11":row["before"],
                "finalDescriptorMetadata11":now,"finalPathMetadata11":path_now,
                "owner5Stable":True,
                "full11Stable":now==row["before"] and path_now==row["before"]})
        final_file = meta(os.stat(FILE_NAME,dir_fd=current,follow_symlinks=False))
        final_fd = meta(os.fstat(fd))
        need(final_file==FILE_META and final_fd==FILE_META,"gzip final full11")
        result.update({"bytes":wanted,"sha256":hashlib.sha256(data).hexdigest(),
            "base64":base64.b64encode(data).decode("ascii"),
            "beforeMetadata11":before,"openMetadata11":at_open,
            "afterReadMetadata11":at_after,"afterPathMetadata11":path_after,
            "finalPathMetadata11":final_file,"finalDescriptorMetadata11":final_fd,
            "ancestors":ancestor_rows,"endOfFileObserved":eof,
            "beforeOpenAfterFinalFull11Equal":True})
        check()
        success = True
    except BaseException as exc:
        result["error"] = type(exc).__name__ + ": " + str(exc)[:1200]
    finally:
        for fd in sorted(FDS,reverse=True):
            closed(fd)
    if FDS or CLOSE_ERRORS:
        success = False
        result["error"] = "descriptor closure is not qualified"
    result["allOwnedDescriptorsClosed"] = not FDS and not CLOSE_ERRORS
    result["descriptorCleanupErrors"] = CLOSE_ERRORS
    result["resourcesAfter"] = observations()
    result["secondsBeforeStdout"] = time.monotonic()-START
    result["status"] = "PASS_EXACT_GZIP_CHUNK_NOT_FULL_CAPTURE_ADMISSION" if success else "FAIL_CHUNK_UNQUALIFIED"
    wire = json.dumps(result,sort_keys=True,ensure_ascii=True,separators=(",",":")).encode("ascii")+b"\n"
    need(len(wire)<=MAX_WIRE,"complete original stdout<=100KiB")
    if success:
        check()
    sys.stdout.buffer.write(wire)
    sys.stdout.buffer.flush()
    if success:
        check()
    need(time.monotonic()<START+15.0,"outer terminal retrieval deadline")
    signal.setitimer(signal.ITIMER_REAL,0)
    return 0 if success else 1

if __name__=="__main__":
    raise SystemExit(main())
