"""Exactly four changed regular-file hashes and four changed raw symlink targets.
Strict current full11; no unchanged payload, GNU/child, enumeration or reuse grant.
"""
import sys
sys.dont_write_bytecode = True
import base64,fcntl,hashlib,json,os,resource,signal,stat,struct,time,zlib
START = time.monotonic()
DEADLINE = START + 10.0
PAYLOAD_TEXT = r'''{
  "schema": "pinkha-gnu7-exact-changed-four-file-four-link-byte-witness-inputs-v1",
  "originalCurrentRows": {
    "gitBlob": "eec42451cc7ba71f5f0bb4f0b1b2adab51b44bc8",
    "bytes": 54530,
    "sha256": "921138c8f49bd6c8002c3c5c610617a8c94d1010d5b4f2a06cffebeaa352b4f3"
  },
  "current66": {
    "gitBlob": "b12895e4f7f90b441b023ac893a824e22ff62b4f",
    "bytes": 29942,
    "sha256": "268168b4a7e353ba414e507b72413d0ba4b6928cfc443ceae33de4f0fae4ba5d"
  },
  "current66RootQualification": {
    "gitBlob": "2d96dd3da2cc438776866d53fb71f08ccc4986f2",
    "bytes": 10164,
    "sha256": "7e3c18c7145d11586099c07f7cf6f66659469738a25676af0c0a91f7b9defb6e"
  },
  "current23": {
    "gitBlob": "3b3de9c189904b1ee32820534a4a4928147dbec2",
    "bytes": 10520,
    "sha256": "1a02fe42e64cde93509e2b5e60b5e0f2c500330b21408f40009326704ccf6281"
  },
  "current23RootQualification": {
    "gitBlob": "413b5ff34c1cac164d7dce47bbcdf16b1043d16c",
    "bytes": 16719,
    "sha256": "eefe37e064d942e57fb8a2fd7a6dd11dd2803b4aef34c70772f3e106e17afcde"
  },
  "originalExpectationPreserved": true,
  "files": 4,
  "filePayloadBytes": 3691896,
  "symlinks": 4,
  "symlinkTargetBytes": 77,
  "currentFull11RequiredExactly": true,
  "currentReadlinkMayNotIgnoreAtime": true,
  "noUnchangedFileOrSymlinkPayloadReads": true,
  "noGNUOrOriginalNineteenReplay": true,
  "rows": [
    {
      "path": "/usr/bin/aarch64-linux-gnu-ld.bfd",
      "kind": "file",
      "originalFull11": [
        "2049",
        "27339",
        "33261",
        "0",
        "0",
        "1",
        "1710520",
        "3352",
        "1795880060549340764",
        "1795561426000000000",
        "1795761442344644166"
      ],
      "currentFull11": [
        "2049",
        "27339",
        "33261",
        "0",
        "0",
        "1",
        "1710520",
        "3352",
        "1795973490697168121",
        "1795561426000000000",
        "1795761442344644166"
      ],
      "bytes": 1710520,
      "sha256": "aac012933892966dfa15721410d78f79a8f90a67df939b1a0dd9fbe4c9f7c142"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libbfd-2.42-system.so",
      "kind": "file",
      "originalFull11": [
        "2049",
        "27650",
        "33188",
        "0",
        "0",
        "1",
        "1648264",
        "3232",
        "1795880060505340521",
        "1795561426000000000",
        "1795761442497645034"
      ],
      "currentFull11": [
        "2049",
        "27650",
        "33188",
        "0",
        "0",
        "1",
        "1648264",
        "3232",
        "1795973490701168144",
        "1795561426000000000",
        "1795761442497645034"
      ],
      "bytes": 1648264,
      "sha256": "f4d5f4c5d02754e67c9a28a6ded40f8c01c1d54a449caa3e773965559cf9da5f"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libctf.so.0.0.0",
      "kind": "file",
      "originalFull11": [
        "2049",
        "27306",
        "33188",
        "0",
        "0",
        "1",
        "265360",
        "520",
        "1795880060553340786",
        "1795561426000000000",
        "1795761441794641048"
      ],
      "currentFull11": [
        "2049",
        "27306",
        "33188",
        "0",
        "0",
        "1",
        "265360",
        "520",
        "1795973490711168203",
        "1795561426000000000",
        "1795761441794641048"
      ],
      "bytes": 265360,
      "sha256": "4702dd4f56a0d3cecb8fcfd999692c4cb1c2d465c86194a1cb6f8d545710e5b5"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libsframe.so.1.0.0",
      "kind": "file",
      "originalFull11": [
        "2049",
        "29799",
        "33188",
        "0",
        "0",
        "1",
        "67752",
        "136",
        "1795880060511340555",
        "1795561426000000000",
        "1795761442808646797"
      ],
      "currentFull11": [
        "2049",
        "29799",
        "33188",
        "0",
        "0",
        "1",
        "67752",
        "136",
        "1795973490736168349",
        "1795561426000000000",
        "1795761442808646797"
      ],
      "bytes": 67752,
      "sha256": "8e9034d71e37faa9dad221826db3f563c42bcb1a2a7c875a5b8b662612906673"
    },
    {
      "path": "/usr/bin/aarch64-linux-gnu-ld",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "27640",
        "41471",
        "0",
        "0",
        "1",
        "24",
        "0",
        "1795880060543340731",
        "1795561426000000000",
        "1795761442347644183"
      ],
      "currentFull11": [
        "2049",
        "27640",
        "41471",
        "0",
        "0",
        "1",
        "24",
        "0",
        "1795973490664167928",
        "1795561426000000000",
        "1795761442347644183"
      ],
      "targetBase64": "YWFyY2g2NC1saW51eC1nbnUtbGQuYmZk",
      "targetBytes": 24,
      "targetSHA256": "9217abe3fa9d6679f564c3f09b29dfa3e5306350fadc68d1451c75ffd6a1b41e"
    },
    {
      "path": "/usr/bin/ld",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "28933",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795880060543340731",
        "1795561426000000000",
        "1795761442597645601"
      ],
      "currentFull11": [
        "2049",
        "28933",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795973490664167928",
        "1795561426000000000",
        "1795761442597645601"
      ],
      "targetBase64": "YWFyY2g2NC1saW51eC1nbnUtbGQ=",
      "targetBytes": 20,
      "targetSHA256": "66d58a235bd16a87523430c25e29fa62a1ddec8b069a666a452a93e3d5d7791d"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libctf.so.0",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "27307",
        "41471",
        "0",
        "0",
        "1",
        "15",
        "0",
        "1795880060552340781",
        "1795561426000000000",
        "1795761441794641048"
      ],
      "currentFull11": [
        "2049",
        "27307",
        "41471",
        "0",
        "0",
        "1",
        "15",
        "0",
        "1795973490710168197",
        "1795561426000000000",
        "1795761441794641048"
      ],
      "targetBase64": "bGliY3RmLnNvLjAuMC4w",
      "targetBytes": 15,
      "targetSHA256": "9767e74abed62ddd8e2418a7bc4a2f6292bb76233c41dbe6c9dcffc2ad594d00"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libsframe.so.1",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "29800",
        "41471",
        "0",
        "0",
        "1",
        "18",
        "0",
        "1795880060510340549",
        "1795561426000000000",
        "1795761442808646797"
      ],
      "currentFull11": [
        "2049",
        "29800",
        "41471",
        "0",
        "0",
        "1",
        "18",
        "0",
        "1795973490716500634",
        "1795561426000000000",
        "1795761442808646797"
      ],
      "targetBase64": "bGlic2ZyYW1lLnNvLjEuMC4w",
      "targetBytes": 18,
      "targetSHA256": "f9b8d67bf129b1221c49fe7264d0ff97c6e55535399bbbd67f687138677da64c"
    }
  ],
  "ancestors": [
    {
      "path": "/",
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
      ]
    },
    {
      "path": "/usr",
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
      ]
    },
    {
      "path": "/usr/bin",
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
      ]
    },
    {
      "path": "/usr/lib",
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
      ]
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu",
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
      ]
    }
  ]
}
'''
PAYLOAD_PIN = {"gitBlob":"b11b1eaf2f850f81e95c822d06137655784ca88e","bytes":8530,"sha256":"7839f0892f0d616dc80dd5f971f19ad35649936cab6cae65eb349bb044ba44c2"}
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
READ_REQUESTED = 0
READ_BYTES = 0
READ_CALLS = 0
READLINK_CALLS = 0
TARGET_BYTES = 0
HASH_OBSERVATIONS = []
LINK_OBSERVATIONS = []
ANCESTOR_OBSERVATIONS = {}
ANCESTORS = {}
INITIAL_LIFETIME_RSS_KIB = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def check_time():
    need(time.monotonic() < DEADLINE,"fixed ten-second file-link diagnostic")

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
    need(OPERATIONS < 8192,"finite named open/stat operation bound")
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

def open_leaf(name,parent):
    global PEAK_FDS
    flags=os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC
    fd=counted(own_open,name,flags,dir_fd=parent)
    PEAK_FDS=max(PEAK_FDS,len(FDS))
    return fd

def read_chunk(fd,count):
    global READ_REQUESTED,READ_BYTES,READ_CALLS
    check_time()
    need(type(count) is int and 0<count<=65536 and READ_CALLS<128 and
         READ_REQUESTED+count<=4194304,"prospective four-file streaming/EOF bound")
    READ_REQUESTED+=count
    READ_CALLS+=1
    value=counted(os.read,fd,count)
    READ_BYTES+=len(value)
    need(READ_BYTES<=3691900,"four exact payloads plus at most four EOF probe bytes")
    return value

def hash_file(row,parent,name):
    global PEAK_FDS
    wanted=row["currentFull11"]
    need(meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))==wanted,
         "exact current full11 immediately before the only payload open")
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_NONBLOCK|os.O_CLOEXEC
    fd=counted(own_open,name,flags,dir_fd=parent)
    PEAK_FDS=max(PEAK_FDS,len(FDS))
    opened=meta(counted(os.fstat,fd))
    named=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
    actual_flags=counted(fcntl.fcntl,fd,fcntl.F_GETFL)
    need(opened==wanted==named and stat.S_ISREG(int(opened[2])) and
         (actual_flags&os.O_ACCMODE)==os.O_RDONLY and
         actual_flags&os.O_NOATIME and actual_flags&os.O_NOFOLLOW and
         actual_flags&os.O_NONBLOCK and not counted(os.get_inheritable,fd),
         "exact current ordinary noninheritable NOATIME readonly descriptor")
    digest=hashlib.sha256()
    size=0
    remaining=row["bytes"]
    while remaining:
        block=read_chunk(fd,min(65536,remaining))
        need(block,"complete fixed-size regular file before EOF")
        digest.update(block)
        size+=len(block)
        remaining-=len(block)
    need(read_chunk(fd,1)==b"","exact regular-file EOF after declared size")
    after=meta(counted(os.fstat,fd))
    named_after=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
    record={"path":row["path"],"bytes":size,"sha256":digest.hexdigest(),
            "beforeFull11":list(wanted),"openedFull11":opened,"namedFull11":named,
            "afterFull11":after,"namedAfterFull11":named_after,
            "wholeOriginalBytesAndHashExact":size==row["bytes"] and digest.hexdigest()==row["sha256"],
            "allCurrentFull11Exact":opened==named==after==named_after==wanted,
            "requestedNoAtime":True,"observedNoAtime":bool(actual_flags&os.O_NOATIME)}
    HASH_OBSERVATIONS.append(record)
    need(record["wholeOriginalBytesAndHashExact"] and record["allCurrentFull11Exact"],
         "complete original bytes/SHA256 and every current full11 remain exact")
    return record

def read_target(row,parent,name,leaf):
    global READLINK_CALLS,TARGET_BYTES
    wanted=row["currentFull11"]
    need(READLINK_CALLS<4 and 0<int(wanted[6])<=128 and
         meta(counted(os.fstat,leaf))==wanted==
         meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False)),
         "one of four exact current symlink targets before readlink")
    READLINK_CALLS+=1
    target=os.fsencode(counted(os.readlink,name,dir_fd=parent))
    TARGET_BYTES+=len(target)
    need(len(target)<=128 and TARGET_BYTES<=512 and b"\0" not in target,
         "finite raw target bytes from only the four declared symlinks")
    encoded=base64.b64encode(target).decode("ascii")
    after=meta(counted(os.fstat,leaf))
    named_after=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
    record={"path":row["path"],"targetBase64":encoded,"targetBytes":len(target),
            "targetSHA256":hashlib.sha256(target).hexdigest(),
            "beforeFull11":list(wanted),"afterFull11":after,
            "namedAfterFull11":named_after,
            "wholeOriginalTargetExact":encoded==row["targetBase64"] and
                 len(target)==row["targetBytes"] and
                 hashlib.sha256(target).hexdigest()==row["targetSHA256"],
            "allCurrentFull11Exact":after==named_after==wanted}
    LINK_OBSERVATIONS.append(record)
    need(record["wholeOriginalTargetExact"] and record["allCurrentFull11Exact"],
         "complete original link target and exact current full11 including atime")
    return record

def observe(row,read_payload=False):
    path,kind=row["path"],row["kind"]
    wanted=row["currentFull11"]
    expected_type=stat.S_ISREG if kind=="file" else stat.S_ISLNK
    root=open_dir("/")
    try:
        before_root=meta(counted(os.fstat,root))
        need(before_root==ANCESTORS["/"]==
             meta(counted(os.stat,"/",follow_symlinks=False)),
             "exact received current root full11 and physical name")
        ANCESTOR_OBSERVATIONS["/"]=list(before_root)
        parent=root
        links=[]
        parts=path.split("/")[1:]
        prefix=""
        for index,name in enumerate(parts):
            leaf=index==len(parts)-1
            prefix+="/"+name
            expected=wanted if leaf else ANCESTORS[prefix]
            before=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
            need(before==expected and
                 (expected_type(int(before[2])) if leaf else stat.S_ISDIR(int(before[2]))),
                 "exact current physical ancestor or declared regular/symlink leaf")
            child=open_leaf(name,parent) if leaf else open_dir(name,parent)
            opened=meta(counted(os.fstat,child))
            named=meta(counted(os.stat,name,dir_fd=parent,follow_symlinks=False))
            need(opened==before==named==expected,"exact current discovery/open/name full11")
            links.append((parent,name,child,before))
            if not leaf:
                ANCESTOR_OBSERVATIONS[prefix]=list(before)
            parent=child
        current=meta(counted(os.fstat,parent))
        need(current==wanted and expected_type(int(current[2])),
             "final pinned leaf has exactly the declared current full11/type")
        observed={"full11":current}
        if read_payload:
            parent_fd,name,leaf,_before=links[-1]
            if kind=="file":
                observed["freshWholeHash"]=hash_file(row,parent_fd,name)
            else:
                observed["freshTarget"]=read_target(row,parent_fd,name,leaf)
        for parent_fd,name,child,before in links:
            need(meta(counted(os.fstat,child))==before==
                 meta(counted(os.stat,name,dir_fd=parent_fd,follow_symlinks=False)),
                 "every physical ancestor and leaf remains exact after the bounded observation")
        need(meta(counted(os.fstat,root))==before_root==
             meta(counted(os.stat,"/",follow_symlinks=False)),
             "the received current root full11 remains exact")
        return observed
    finally:
        cleanup()
        need(custody()["allClosed"],"positive descriptor closure after one fixed path")

def encode_frame(value):
    raw=json.dumps(value,sort_keys=True,separators=(",",":"),
                   ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(raw)<=65536,"complete canonical raw JSON exceeds64KiB")
    compressor=zlib.compressobj(9,zlib.DEFLATED,-15)
    body=(b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff"+
          compressor.compress(raw)+compressor.flush()+
          struct.pack("<II",zlib.crc32(raw)&0xffffffff,len(raw)))
    envelope={"rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
              "gzipBytes":len(body),"body":base64.b64encode(body).decode("ascii")}
    wire=json.dumps(envelope,sort_keys=True,separators=(",",":"),
                    ensure_ascii=True,allow_nan=False).encode("ascii")
    need(len(wire)<=32768,"complete four-key envelope exceeds32KiB")
    return wire+b"\n"

def stopped(_signum,_frame):
    raise RuntimeError("fixed ten-second file-link diagnostic alarm")

out={"schema":"pinkha-gnu7-fixed-changed-filelink8-byte-witness-v1","status":"FAIL",
     "expectedProjectionPin":PAYLOAD_PIN,"rows":[],"completedPasses":0,
     "payloadBytesRead":0,"payloadRequestedBytes":0,"readCalls":0,
     "readlinkOperations":0,"targetBytesRead":0,"directoryNamesEnumerated":0,
     "children":0,"targetWrites":0,"networkOperations":0,"xattrReads":0,
     "GNUCommands":0,"originalNineteenReplayed":0,"unchangedPayloadBytesRead":0,
     "originalExpectedMetadataUnmodified":True,"causeAttributed":False,
     "runtimeOrReuseAcceptance":False,"completeResultRetained":True}
exit_code=1
try:
    need(sys.platform=="linux" and os.uname().nodename=="torah-social" and
         os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0,
         "existing root Oracle Linux aarch64")
    raw=PAYLOAD_TEXT.encode("ascii")
    need(len(raw)==PAYLOAD_PIN["bytes"]<=16384 and
         hashlib.sha256(raw).hexdigest()==PAYLOAD_PIN["sha256"] and
         hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()==PAYLOAD_PIN["gitBlob"],
         "exact immutable received changed-eight projection")
    payload=json.loads(raw)
    need(set(payload)=={"schema","originalCurrentRows","current66","current66RootQualification",
         "current23","current23RootQualification","originalExpectationPreserved",
         "files","filePayloadBytes","symlinks","symlinkTargetBytes",
         "currentFull11RequiredExactly","currentReadlinkMayNotIgnoreAtime",
         "noUnchangedFileOrSymlinkPayloadReads","noGNUOrOriginalNineteenReplay",
         "rows","ancestors"} and
         payload["schema"]=="pinkha-gnu7-exact-changed-four-file-four-link-byte-witness-inputs-v1" and
         all(payload[key] is True for key in ("originalExpectationPreserved",
             "currentFull11RequiredExactly","currentReadlinkMayNotIgnoreAtime",
             "noUnchangedFileOrSymlinkPayloadReads","noGNUOrOriginalNineteenReplay")) and
         (payload["files"],payload["filePayloadBytes"],payload["symlinks"],
          payload["symlinkTargetBytes"])==(4,3691896,4,77),
         "closed exact original/current provenance and four-plus-four scope")
    rows=payload["rows"]
    expected_paths=[
        "/usr/bin/aarch64-linux-gnu-ld.bfd",
        "/usr/lib/aarch64-linux-gnu/libbfd-2.42-system.so",
        "/usr/lib/aarch64-linux-gnu/libctf.so.0.0.0",
        "/usr/lib/aarch64-linux-gnu/libsframe.so.1.0.0",
        "/usr/bin/aarch64-linux-gnu-ld",
        "/usr/bin/ld",
        "/usr/lib/aarch64-linux-gnu/libctf.so.0",
        "/usr/lib/aarch64-linux-gnu/libsframe.so.1"]
    need(type(rows) is list and len(rows)==8 and
         [row["path"] for row in rows]==expected_paths and
         [row["kind"] for row in rows]==["file"]*4+["symlink"]*4,
         "only eight exact predetermined physical leaves")
    for row in rows:
        check_time()
        wanted=row["currentFull11"]
        original=row["originalFull11"]
        need(all(type(value) is list and len(value)==11 and
             all(type(x) is str and x.isascii() and x.isdecimal() and x==str(int(x))
                 for x in value) for value in (wanted,original)) and
             [i for i in range(11) if wanted[i]!=original[i]]==[8] and
             wanted[0]=="2049" and wanted[3:6]==["0","0","1"],
             "genuine original/current atime-only transition; no live atime exception")
        if row["kind"]=="file":
            need(set(row)=={"path","kind","originalFull11","currentFull11","bytes","sha256"} and
                 stat.S_ISREG(int(wanted[2])) and type(row["bytes"]) is int and
                 0<row["bytes"]<=1710520 and row["bytes"]==int(wanted[6]) and
                 type(row["sha256"]) is str and len(row["sha256"])==64 and
                 all(c in "0123456789abcdef" for c in row["sha256"]),
                 "one exact current ordinary file and retained complete SHA256")
        else:
            need(set(row)=={"path","kind","originalFull11","currentFull11","targetBase64",
                            "targetBytes","targetSHA256"} and
                 stat.S_ISLNK(int(wanted[2])) and type(row["targetBytes"]) is int and
                 0<row["targetBytes"]<=128 and row["targetBytes"]==int(wanted[6]) and
                 type(row["targetBase64"]) is str and len(row["targetBase64"])<=172,
                 "one exact current symlink and finite original raw target")
            target=base64.b64decode(row["targetBase64"],validate=True)
            need(len(target)==row["targetBytes"] and b"\0" not in target and
                 base64.b64encode(target).decode("ascii")==row["targetBase64"] and
                 hashlib.sha256(target).hexdigest()==row["targetSHA256"],
                 "canonical original complete raw target and SHA256")
    need(sum(row["bytes"] for row in rows[:4])==3691896 and
         sum(row["targetBytes"] for row in rows[4:])==77,
         "exact complete four-file/four-target byte declarations")
    parent_rows=payload["ancestors"]
    need(type(parent_rows) is list and len(parent_rows)==5 and
         [row["path"] for row in parent_rows]==[
             "/","/usr","/usr/bin","/usr/lib","/usr/lib/aarch64-linux-gnu"],
         "only the five physically necessary accepted-current ancestors")
    for row in parent_rows:
        need(set(row)=={"path","metadata11"} and type(row["metadata11"]) is list and
             len(row["metadata11"])==11 and
             all(type(x) is str and x.isascii() and x.isdecimal() and x==str(int(x))
                 for x in row["metadata11"]) and
             stat.S_ISDIR(int(row["metadata11"][2])) and
             row["metadata11"][3:5]==["0","0"],
             "complete current ordinary ancestor full11")
        ANCESTORS[row["path"]]=list(row["metadata11"])
    preserve_inherited_limits()
    OLD_HANDLER=signal.getsignal(signal.SIGALRM)
    need(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"never replace an active borrowed alarm")
    signal.signal(signal.SIGALRM,stopped)
    ALARM_INSTALLED=True
    signal.setitimer(signal.ITIMER_REAL,max(.000001,DEADLINE-time.monotonic()))
    for row in rows:
        check_time()
        actual=observe(row,False)
        need(actual["full11"]==row["currentFull11"],"all eight current leaves admitted before payload")
        out["rows"].append({"path":row["path"],"kind":row["kind"],
            "originalFull11":list(row["originalFull11"]),
            "currentFull11":list(row["currentFull11"]),
            "initialFull11Exact":True,"freshWholeHash":None,"freshTarget":None,
            "finalFull11Exact":False})
    need(set(ANCESTOR_OBSERVATIONS)==set(ANCESTORS),
         "all five current ancestors joined before any payload")
    out["completedPasses"]=1
    for row,record in zip(rows,out["rows"]):
        check_time()
        actual=observe(row,True)
        if row["kind"]=="file":
            record["freshWholeHash"]=actual["freshWholeHash"]
        else:
            record["freshTarget"]=actual["freshTarget"]
    need(len(HASH_OBSERVATIONS)==4 and len(LINK_OBSERVATIONS)==4 and
         READ_BYTES==3691896 and 3691900<=READ_REQUESTED<=4194304 and
         READ_CALLS<=128 and READLINK_CALLS==4 and TARGET_BYTES==77,
         "only four complete file hashes and four exact original link targets")
    out["completedPasses"]=2
    for row,record in zip(rows,out["rows"]):
        need(observe(row,False)["full11"]==row["currentFull11"],
             "complete final eight-leaf metadata pass remains exactly current")
        record["finalFull11Exact"]=True
    out["completedPasses"]=3
    need(set(ANCESTOR_OBSERVATIONS)==set(ANCESTORS) and PEAK_FDS<=6,
         "exact five ancestor paths and statically bounded six owned descriptors")
    check_time()
    out["status"]="EXACT_CHANGED4_FILES4_TARGETS_VERIFIED_NO_GNU_REUSE_GRANT"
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
out["namedOpenStatReadOperations"]=OPERATIONS
out["peakOwnedDescriptors"]=PEAK_FDS
out["payloadBytesRead"]=READ_BYTES
out["payloadRequestedBytes"]=READ_REQUESTED
out["readCalls"]=READ_CALLS
out["readlinkOperations"]=READLINK_CALLS
out["targetBytesRead"]=TARGET_BYTES
out["wholeHashObservations"]=HASH_OBSERVATIONS
out["linkTargetObservations"]=LINK_OBSERVATIONS
out["ancestorRows"]=[{"path":path,"currentFull11":ANCESTOR_OBSERVATIONS[path]}
                     for path in sorted(ANCESTOR_OBSERVATIONS)]
out["providerProcessLifetimeMaxRSSKiBBefore"]=INITIAL_LIFETIME_RSS_KIB
out["providerProcessLifetimeMaxRSSKiBAfter"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
out["rssCounterScope"]="Inherited provider process-lifetime high-water mark, not a fresh worker peak."
out["seconds"]=time.monotonic()-START
if not out["allOwnedDescriptorsClosed"] or RESTORATION_ERRORS or out["seconds"]>=10:
    out["status"]="FAIL"
    exit_code=1
try:
    check_time()
    wire=encode_frame(out)
    check_time()
except BaseException as error:
    exit_code=1
    fallback={"schema":out["schema"],"status":"FAIL","completeResultRetained":False,
        "error":{"type":type(error).__name__,"message":str(error)[:1200]},
        "priorStatus":out["status"],"priorError":out.get("error"),
        "expectedProjectionPin":PAYLOAD_PIN,"completedPasses":out["completedPasses"],
        "observedRowsOmitted":len(out["rows"]),"namedOpenStatReadOperations":OPERATIONS,
        "allOwnedDescriptorsClosed":out["allOwnedDescriptorsClosed"],
        "descriptorCustody":out["descriptorCustody"],
        "alarmRestorationErrors":RESTORATION_ERRORS,"appliedResourceLimits":LIMIT_OBSERVATIONS,
        "payloadBytesRead":READ_BYTES,"payloadRequestedBytes":READ_REQUESTED,
        "readCalls":READ_CALLS,"readlinkOperations":READLINK_CALLS,"targetBytesRead":TARGET_BYTES,
        "children":0,"targetWrites":0,"originalNineteenReplayed":0,
        "runtimeOrReuseAcceptance":False}
    wire=encode_frame(fallback)
sys.stdout.buffer.write(wire)
sys.stdout.buffer.flush()
check_time()
raise SystemExit(exit_code)
