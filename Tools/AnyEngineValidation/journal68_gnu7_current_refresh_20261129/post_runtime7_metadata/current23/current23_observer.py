"""Fixed 23-namespace current-metadata diagnosis after original GNU7 refusal.
No payload reads, directory enumeration, source import, child, network or reuse grant.
"""
import sys
sys.dont_write_bytecode = True
import hashlib,json,os,resource,signal,stat,time
START = time.monotonic()
DEADLINE = START + 10.0
PAYLOAD_TEXT = r'''{
  "schema": "pinkha-gnu7-current-namespace23-received-extraction-v1",
  "scope": "Exact23 namespace full11 expectations already admitted by the GNU7 refresh capsule; a new metadata-only comparison grants no payload, GNU or future reuse authority.",
  "currentCapsule": {
    "gitBlob": "ff0d597ce5009d4f0b20c46ba5b856295301dbcd",
    "bytes": 187990,
    "sha256": "b2ae60578f635ed087333ea5c3ee68daf511d8796054e4c36b9b9c758b47a263"
  },
  "packet": {
    "gitBlob": "f93955ef22c9ff8c8064e02b5ea7ac49ff0d9bbd",
    "bytes": 51713,
    "sha256": "6dd3264f1827417810ff68dbdb20fee3a5dcdbdb2cdbe864dc1ad4c91557e3cd"
  },
  "baselineObservation": {
    "gitBlob": "3b3de9c189904b1ee32820534a4a4928147dbec2",
    "bytes": 10520,
    "sha256": "1a02fe42e64cde93509e2b5e60b5e0f2c500330b21408f40009326704ccf6281"
  },
  "baselineRootQualification": {
    "gitBlob": "413b5ff34c1cac164d7dce47bbcdf16b1043d16c",
    "bytes": 16719,
    "sha256": "eefe37e064d942e57fb8a2fd7a6dd11dd2803b4aef34c70772f3e106e17afcde"
  },
  "namespaces": [
    {
      "metadata11": [
        "2049",
        "2",
        "16877",
        "0",
        "0",
        "24",
        "4096",
        "8",
        "1795946849021999087",
        "1795858723017323876",
        "1795858723017323876"
      ],
      "path": "/"
    },
    {
      "metadata11": [
        "2049",
        "38",
        "16877",
        "0",
        "0",
        "132",
        "12288",
        "24",
        "1795956272870669761",
        "1795955311563043295",
        "1795955311563043295"
      ],
      "path": "/etc"
    },
    {
      "metadata11": [
        "2049",
        "1668",
        "16877",
        "0",
        "0",
        "3",
        "4096",
        "8",
        "1795958765418413264",
        "1795381952609938289",
        "1795381952609938289"
      ],
      "path": "/mnt"
    },
    {
      "metadata11": [
        "2064",
        "2",
        "17917",
        "1001",
        "1002",
        "20",
        "4096",
        "8",
        "1795971443566254763",
        "1795776906848091757",
        "1795776906848091757"
      ],
      "path": "/mnt/development"
    },
    {
      "metadata11": [
        "2064",
        "4718593",
        "17917",
        "1001",
        "1002",
        "4",
        "4096",
        "8",
        "1795971446320270994",
        "1795391244183714286",
        "1795391244183714286"
      ],
      "path": "/mnt/development/toolchains"
    },
    {
      "metadata11": [
        "2064",
        "4718595",
        "17917",
        "1001",
        "1002",
        "3",
        "4096",
        "8",
        "1795971446323271012",
        "1795390904753709904",
        "1795390909220736411"
      ],
      "path": "/mnt/development/toolchains/go1.27.4"
    },
    {
      "metadata11": [
        "2064",
        "4718596",
        "17917",
        "1001",
        "1002",
        "10",
        "4096",
        "8",
        "1795971446324271017",
        "1793651780000000000",
        "1795390909220736411"
      ],
      "path": "/mnt/development/toolchains/go1.27.4/go"
    },
    {
      "metadata11": [
        "2064",
        "4718725",
        "17917",
        "1001",
        "1002",
        "58",
        "4096",
        "8",
        "1795971446330271053",
        "1793651780000000000",
        "1795390909218736399"
      ],
      "path": "/mnt/development/toolchains/go1.27.4/go/src"
    },
    {
      "metadata11": [
        "2064",
        "4728887",
        "17917",
        "1001",
        "1002",
        "11",
        "12288",
        "24",
        "1795971446593272603",
        "1793651780000000000",
        "1795390909132735889"
      ],
      "path": "/mnt/development/toolchains/go1.27.4/go/src/net"
    },
    {
      "metadata11": [
        "2064",
        "4729733",
        "17917",
        "1001",
        "1002",
        "14",
        "28672",
        "64",
        "1795971446619272756",
        "1793651780000000000",
        "1795390909128735865"
      ],
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime"
    },
    {
      "metadata11": [
        "2064",
        "4729787",
        "17917",
        "1001",
        "1002",
        "2",
        "4096",
        "8",
        "1795971446651272945",
        "1793651780000000000",
        "1795390909128735865"
      ],
      "path": "/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo"
    },
    {
      "metadata11": [
        "2049",
        "1682",
        "16877",
        "0",
        "0",
        "12",
        "4096",
        "8",
        "1795901764698181528",
        "1788472945679386376",
        "1788472945679386376"
      ],
      "path": "/usr"
    },
    {
      "metadata11": [
        "2049",
        "1683",
        "16877",
        "0",
        "0",
        "2",
        "36864",
        "72",
        "1795935247023805985",
        "1795761442614687537",
        "1795761442614687537"
      ],
      "path": "/usr/bin"
    },
    {
      "metadata11": [
        "2049",
        "2647",
        "16877",
        "0",
        "0",
        "41",
        "4096",
        "8",
        "1795900802612477944",
        "1795675256784231161",
        "1795675256784231161"
      ],
      "path": "/usr/include"
    },
    {
      "metadata11": [
        "2049",
        "4177",
        "16877",
        "0",
        "0",
        "88",
        "4096",
        "8",
        "1795959236536204806",
        "1795587855035194678",
        "1795587855035194678"
      ],
      "path": "/usr/lib"
    },
    {
      "metadata11": [
        "2049",
        "4852",
        "16877",
        "0",
        "0",
        "61",
        "69632",
        "144",
        "1795959236535204800",
        "1795761490787918986",
        "1795761490787918986"
      ],
      "path": "/usr/lib/aarch64-linux-gnu"
    },
    {
      "metadata11": [
        "2049",
        "533265",
        "16877",
        "0",
        "0",
        "3",
        "4096",
        "8",
        "1795901767494197937",
        "1795391112114936452",
        "1795391112114936452"
      ],
      "path": "/usr/lib/gcc"
    },
    {
      "metadata11": [
        "2049",
        "533266",
        "16877",
        "0",
        "0",
        "3",
        "4096",
        "8",
        "1795916993053850314",
        "1795391112114936452",
        "1795391112114936452"
      ],
      "path": "/usr/lib/gcc/aarch64-linux-gnu"
    },
    {
      "metadata11": [
        "2049",
        "533267",
        "16877",
        "0",
        "0",
        "4",
        "4096",
        "8",
        "1795916995714866602",
        "1795391115067953869",
        "1795391115067953869"
      ],
      "path": "/usr/lib/gcc/aarch64-linux-gnu/13"
    },
    {
      "metadata11": [
        "2049",
        "83609",
        "16877",
        "0",
        "0",
        "13",
        "4096",
        "8",
        "1795901787352314470",
        "1795391110555927257",
        "1795391110555927257"
      ],
      "path": "/usr/libexec"
    },
    {
      "metadata11": [
        "2049",
        "533222",
        "16877",
        "0",
        "0",
        "3",
        "4096",
        "8",
        "1795901787358314505",
        "1795391110555927257",
        "1795391110555927257"
      ],
      "path": "/usr/libexec/gcc"
    },
    {
      "metadata11": [
        "2049",
        "533223",
        "16877",
        "0",
        "0",
        "3",
        "4096",
        "8",
        "1795901787359314511",
        "1795391110555927257",
        "1795391110555927257"
      ],
      "path": "/usr/libexec/gcc/aarch64-linux-gnu"
    },
    {
      "metadata11": [
        "2049",
        "533224",
        "16877",
        "0",
        "0",
        "2",
        "4096",
        "8",
        "1795901787359314511",
        "1795391113939947216",
        "1795391113939947216"
      ],
      "path": "/usr/libexec/gcc/aarch64-linux-gnu/13"
    }
  ],
  "originalExpectationPreserved": true
}
'''
PAYLOAD_PIN = {"gitBlob":"3832566423b46798914c59c5e5034cdea204c6da","bytes":7934,"sha256":"1faf500d8577e8c2512c8ad1ac337c96a5da4be1b9c09efb5112026605000e7e"}
FDS = {}
ORPHAN = None
SCANNER = None
CLOSE_ERRORS = []
LIMIT_OBSERVATIONS = []
OWNED_SIGNALS = {signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
OPERATIONS = 0
PEAK_FDS = 0
OLD_HANDLER = None
ALARM_INSTALLED = False
RESTORATION_ERRORS = []
def check_time():
    need(time.monotonic() < DEADLINE,"fixed ten-second namespace diagnostic")

def need(value,message):
    if not value:
        raise RuntimeError(message)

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
    specs=(("AS",resource.RLIMIT_AS,67108864,67108864),
           ("CPU",resource.RLIMIT_CPU,2,3),
           ("NOFILE",resource.RLIMIT_NOFILE,32,32),
           ("FSIZE",resource.RLIMIT_FSIZE,0,0),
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


def counted(operation,*args,**kwargs):
    global OPERATIONS
    check_time()
    need(OPERATIONS < 2048,"finite named open/stat operation bound")
    OPERATIONS += 1
    return operation(*args,**kwargs)

def meta(value):
    return [str(x) for x in (value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_gid,
        value.st_nlink,value.st_size,value.st_blocks,value.st_atime_ns,value.st_mtime_ns,value.st_ctime_ns)]

def open_dir(name,parent=None):
    global PEAK_FDS
    flags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
    fd=counted(own_open,name,flags,dir_fd=parent)
    PEAK_FDS=max(PEAK_FDS,len(FDS))
    return fd

def observe(path):
    root=open_dir("/")
    try:
        before_root=meta(counted(os.fstat,root))
        need(meta(counted(os.stat,"/",follow_symlinks=False))==before_root,
             "root descriptor and physical name full11")
        parent=root
        links=[]
        for name in path.split("/")[1:]:
            if not name:
                continue
            before=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
            need(stat.S_ISDIR(int(before[2])),"ordinary physical directory")
            child=open_dir(name,parent)
            need(meta(counted(os.fstat,child))==before==
                 meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False)),
                 "directory discovery/open/name full11")
            links.append((parent,name,child,before))
            parent=child
        current=meta(counted(os.fstat,parent))
        for parent_fd,name,child,before in links:
            need(meta(counted(os.fstat,child))==before==
                 meta(counted(os.stat,name,dir_fd=parent_fd,follow_symlinks=False)),
                 "every physical directory remains stable across this observation")
        need(meta(counted(os.fstat,root))==before_root==
             meta(counted(os.stat,"/",follow_symlinks=False)),
             "physical root full11 remains stable")
        return current
    finally:
        cleanup()
        need(custody()["allClosed"],"positive descriptor closure after one path")

def stopped(_signum,_frame):
    raise RuntimeError("fixed ten-second namespace diagnostic alarm")

out={"schema":"pinkha-gnu7-current23-namespace-diagnostic-v1","status":"FAIL",
     "expectedProjectionPin":PAYLOAD_PIN,"rows":[],"completedPasses":0,
     "payloadBytesRead":0,"directoryNamesEnumerated":0,"children":0,"targetWrites":0,
     "networkOperations":0,"xattrReads":0,"GNUCommands":0,"originalNineteenReplayed":0,
     "originalExpectedMetadataUnmodified":True,"causeAttributed":False,
     "runtimeOrReuseAcceptance":False}
exit_code=1
try:
    need(sys.platform=="linux" and os.uname().nodename=="torah-social" and
         os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0,
         "existing root Oracle Linux aarch64")
    raw=PAYLOAD_TEXT.encode("ascii")
    need(len(raw)==PAYLOAD_PIN["bytes"]<=8192 and
         hashlib.sha256(raw).hexdigest()==PAYLOAD_PIN["sha256"] and
         hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()==PAYLOAD_PIN["gitBlob"],
         "exact immutable received expectation projection")
    payload=json.loads(raw)
    need(payload["schema"]=="pinkha-gnu7-current-namespace23-received-extraction-v1" and
         payload["originalExpectationPreserved"] is True,
         "closed genuine current-observer projection")
    rows=payload["namespaces"]
    need(type(rows) is list and len(rows)==23 and len({r["path"] for r in rows})==23,
         "exact23 predetermined namespace paths")
    for row in rows:
        path=row["path"]
        need(set(row)=={"path","metadata11"} and type(path) is str and
             path.startswith("/") and "\\" not in path and "//" not in path and
             "." not in path.split("/") and ".." not in path.split("/") and
             len(path.split("/"))<=10 and (path=="/" or not path.endswith("/")) and
             type(row["metadata11"]) is list and len(row["metadata11"])==11 and
             all(type(x) is str and x.isascii() and x.isdecimal() and x==str(int(x))
                 for x in row["metadata11"]),
             "bounded exact physical path and eleven canonical decimal strings")
    preserve_inherited_limits()
    OLD_HANDLER=signal.getsignal(signal.SIGALRM)
    need(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"never replace an active borrowed alarm")
    signal.signal(signal.SIGALRM,stopped)
    ALARM_INSTALLED=True
    signal.setitimer(signal.ITIMER_REAL,max(.000001,DEADLINE-time.monotonic()))
    for row in rows:
        check_time()
        current=observe(row["path"])
        out["rows"].append({"path":row["path"],"originalFull11":list(row["metadata11"]),
            "currentFull11":current,
            "changedIndices":[i for i in range(11) if row["metadata11"][i]!=current[i]],
            "currentDiscoveryOpenFinalExact":True,"secondPassFull11Exact":False})
    out["completedPasses"]=1
    for row in out["rows"]:
        need(observe(row["path"])==row["currentFull11"],
             "second complete exact23 pass agrees with the first current full11")
        row["secondPassFull11Exact"]=True
    out["completedPasses"]=2
    check_time()
    out["status"]="EXACT23_METADATA_OBSERVED_NO_REUSE_GRANT"
    exit_code=0
except BaseException as error:
    out["error"]={"type":type(error).__name__,"message":str(error)[:1200]}
finally:
    cleanup()
    if ALARM_INSTALLED:
        try:
            signal.setitimer(signal.ITIMER_REAL,0)
        except BaseException as error:
            RESTORATION_ERRORS.append("cancel alarm: "+type(error).__name__)
        try:
            signal.signal(signal.SIGALRM,OLD_HANDLER)
        except BaseException as error:
            RESTORATION_ERRORS.append("restore alarm handler: "+type(error).__name__)
out["descriptorCustody"]=custody()
out["allOwnedDescriptorsClosed"]=out["descriptorCustody"]["allClosed"]
out["alarmRestorationErrors"]=RESTORATION_ERRORS
out["appliedResourceLimits"]=LIMIT_OBSERVATIONS
out["namedOpenStatOperations"]=OPERATIONS
out["peakOwnedDescriptors"]=PEAK_FDS
out["changedNamespaceCount"]=sum(bool(row["changedIndices"]) for row in out["rows"])
out["seconds"]=time.monotonic()-START
if not out["allOwnedDescriptorsClosed"] or RESTORATION_ERRORS or out["seconds"]>=10:
    out["status"]="FAIL"
    exit_code=1
wire=(json.dumps(out,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False)+"\n").encode("ascii")
if len(wire)>32768:
    wire=(json.dumps({"schema":out["schema"],"status":"FAIL","error":"complete output exceeded32KiB",
          "runtimeOrReuseAcceptance":False},sort_keys=True,separators=(",",":"))+"\n").encode("ascii")
    exit_code=1
sys.stdout.buffer.write(wire)
sys.stdout.buffer.flush()
check_time()
raise SystemExit(exit_code)
