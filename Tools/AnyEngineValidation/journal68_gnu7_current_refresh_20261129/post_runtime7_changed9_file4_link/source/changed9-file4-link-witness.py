"""Exactly nine changed regular-file hashes and four changed raw symlink targets.
Strict current full11; no unchanged payload, GNU/child, enumeration or reuse grant.
"""
import sys
sys.dont_write_bytecode = True
import base64,fcntl,hashlib,json,os,resource,signal,stat,struct,time,zlib
START = time.monotonic()
DEADLINE = START + 10.0
PAYLOAD_TEXT = r'''{
  "schema": "pinkha-gnu7-exact-changed-nine-file-four-link-byte-witness-inputs-v1",
  "originalCurrentRows": {
    "gitBlob": "eec42451cc7ba71f5f0bb4f0b1b2adab51b44bc8",
    "bytes": 54530,
    "sha256": "921138c8f49bd6c8002c3c5c610617a8c94d1010d5b4f2a06cffebeaa352b4f3"
  },
  "current66": {
    "gitBlob": "67eb269af75fee24ba09d31f3b6a0f7443c0d413",
    "bytes": 29946,
    "sha256": "9ad76b4b19891a9aefdb09595f356026e61536f47c44382fc95bfbd9d3a3eef9"
  },
  "current66RootQualification": {
    "gitBlob": "35b09a5eaae3e47632e39d4d9c5a5b64d92770b4",
    "bytes": 8415,
    "sha256": "c3b4be263806f415236a3c678d1dd2257b61d6eb3db83b3b0b2ba7672556fe3c"
  },
  "current23": {
    "gitBlob": "03948d5f1457c9c8fe3497d5bd25550ed792a616",
    "bytes": 10512,
    "sha256": "cb80ccc91b70d904b2b800238ed8d0650d7f7cab77048357921c67edee481eb0"
  },
  "current23RootQualification": {
    "gitBlob": "acc1bf2c6cba7f5e5b1c15cd64b612595efbcdcf",
    "bytes": 12452,
    "sha256": "a8cfb7ad02d786ec87cb6ef2e2b2ba940c5c4a973d526d6b24c3688905bf09af"
  },
  "originalExpectationPreserved": true,
  "files": 9,
  "filePayloadBytes": 39813936,
  "symlinks": 4,
  "symlinkTargetBytes": 50,
  "currentFull11RequiredExactly": true,
  "currentReadlinkMayNotIgnoreAtime": true,
  "noUnchangedFileOrSymlinkPayloadReads": true,
  "noGNUOrOriginalNineteenReplay": true,
  "rows": [
    {
      "path": "/usr/bin/aarch64-linux-gnu-as",
      "kind": "file",
      "originalFull11": [
        "2049",
        "27328",
        "33261",
        "0",
        "0",
        "1",
        "464304",
        "912",
        "1795880060493340455",
        "1795561426000000000",
        "1795761442343644161"
      ],
      "currentFull11": [
        "2049",
        "27328",
        "33261",
        "0",
        "0",
        "1",
        "464304",
        "912",
        "1795990780556007853",
        "1795561426000000000",
        "1795761442343644161"
      ],
      "bytes": 464304,
      "sha256": "0a4b64d35e4e7a5498ce20c98b2eb8d9ff03e0734e2b822d19698e3e64f7a2df"
    },
    {
      "path": "/usr/bin/python3.12",
      "kind": "file",
      "originalFull11": [
        "2049",
        "8118",
        "33261",
        "0",
        "0",
        "1",
        "7845048",
        "15328",
        "1795904599677730172",
        "1788171506000000000",
        "1789108964073667889"
      ],
      "currentFull11": [
        "2049",
        "8118",
        "33261",
        "0",
        "0",
        "1",
        "7845048",
        "15328",
        "1795990999451293676",
        "1788171506000000000",
        "1789108964073667889"
      ],
      "bytes": 7845048,
      "sha256": "c86f21d0da9290ece2d7d49a3f7ed52aed59cb029abdf0ea25c79634f6cbe960"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libisl.so.23.3.0",
      "kind": "file",
      "originalFull11": [
        "2049",
        "102267",
        "33188",
        "0",
        "0",
        "1",
        "2104984",
        "4112",
        "1795838902990511701",
        "1727872850000000000",
        "1795391110372926177"
      ],
      "currentFull11": [
        "2049",
        "102267",
        "33188",
        "0",
        "0",
        "1",
        "2104984",
        "4112",
        "1795990780388006866",
        "1727872850000000000",
        "1795391110372926177"
      ],
      "bytes": 2104984,
      "sha256": "82214043361a89715b1bf57119ec4b1efb222e9be91a2d66f5a70de234a4ac99"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libmpc.so.3.3.1",
      "kind": "file",
      "originalFull11": [
        "2049",
        "102274",
        "33188",
        "0",
        "0",
        "1",
        "134232",
        "264",
        "1795838902997511742",
        "1727872851000000000",
        "1795391110466926732"
      ],
      "currentFull11": [
        "2049",
        "102274",
        "33188",
        "0",
        "0",
        "1",
        "134232",
        "264",
        "1795990780394006901",
        "1727872851000000000",
        "1795391110466926732"
      ],
      "bytes": 134232,
      "sha256": "be158750ea9bb031210a7c274f30c88a875f4c0440f27de81578f8ba90de490a"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libopcodes-2.42-system.so",
      "kind": "file",
      "originalFull11": [
        "2049",
        "27653",
        "33188",
        "0",
        "0",
        "1",
        "1381392",
        "2712",
        "1795880060499340488",
        "1795561426000000000",
        "1795761442497645034"
      ],
      "currentFull11": [
        "2049",
        "27653",
        "33188",
        "0",
        "0",
        "1",
        "1381392",
        "2712",
        "1795990780561007882",
        "1795561426000000000",
        "1795761442497645034"
      ],
      "bytes": 1381392,
      "sha256": "ada082f2f287f5481d54bf9601917156bf1b05b766bacc0251efaa2a543365d2"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5",
      "kind": "file",
      "originalFull11": [
        "2049",
        "5157",
        "33188",
        "0",
        "0",
        "1",
        "133296",
        "264",
        "1795904224016542845",
        "1723170801000000000",
        "1787399920938170025"
      ],
      "currentFull11": [
        "2049",
        "5157",
        "33188",
        "0",
        "0",
        "1",
        "133296",
        "264",
        "1795990624669092276",
        "1723170801000000000",
        "1787399920938170025"
      ],
      "bytes": 133296,
      "sha256": "3d128123b494ca9e88f3c237b0912397145af1754e86ea99f460af6857441f19"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libzstd.so.1.5.5",
      "kind": "file",
      "originalFull11": [
        "2049",
        "4882",
        "33188",
        "0",
        "0",
        "1",
        "657432",
        "1288",
        "1795903408157781731",
        "1723170802000000000",
        "1787399920898168656"
      ],
      "currentFull11": [
        "2049",
        "4882",
        "33188",
        "0",
        "0",
        "1",
        "657432",
        "1288",
        "1795989885364744326",
        "1723170802000000000",
        "1787399920898168656"
      ],
      "bytes": 657432,
      "sha256": "fe726238b170b83aa83bf1f8a79109b8b61b9eb45234304511d093bbe5f5fb20"
    },
    {
      "path": "/usr/libexec/gcc/aarch64-linux-gnu/13/cc1",
      "kind": "file",
      "originalFull11": [
        "2049",
        "533225",
        "33261",
        "0",
        "0",
        "1",
        "26761448",
        "52280",
        "1795880060365339748",
        "1766091591000000000",
        "1795391110832928891"
      ],
      "currentFull11": [
        "2049",
        "533225",
        "33261",
        "0",
        "0",
        "1",
        "26761448",
        "52280",
        "1795990780379006813",
        "1766091591000000000",
        "1795391110832928891"
      ],
      "bytes": 26761448,
      "sha256": "64edfe466dd55c4216c006e9fa237af012e4974281dd4d11640aacfc3b3693af"
    },
    {
      "path": "/usr/libexec/gcc/aarch64-linux-gnu/13/collect2",
      "kind": "file",
      "originalFull11": [
        "2049",
        "533343",
        "33261",
        "0",
        "0",
        "1",
        "331800",
        "656",
        "1795838903120512459",
        "1766091591000000000",
        "1795391112788940428"
      ],
      "currentFull11": [
        "2049",
        "533343",
        "33261",
        "0",
        "0",
        "1",
        "331800",
        "656",
        "1795990781571013815",
        "1766091591000000000",
        "1795391112788940428"
      ],
      "bytes": 331800,
      "sha256": "f116dad8aa42ff4feff154ccfb2db9ecc79edcccb5c2e34244aff80ad123ab19"
    },
    {
      "path": "/bin",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "12",
        "41471",
        "0",
        "0",
        "1",
        "7",
        "0",
        "1795903428448900120",
        "1713791283000000000",
        "1787399920529156026"
      ],
      "currentFull11": [
        "2049",
        "12",
        "41471",
        "0",
        "0",
        "1",
        "7",
        "0",
        "1795989864082619060",
        "1713791283000000000",
        "1787399920529156026"
      ],
      "targetBase64": "dXNyL2Jpbg==",
      "targetBytes": 7,
      "targetSHA256": "51eb85985e2f36e92fb2e18d663412b7bb94839f546901884eda4936683d9481"
    },
    {
      "path": "/lib",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "1665",
        "41471",
        "0",
        "0",
        "1",
        "7",
        "0",
        "1795903402378748013",
        "1713791283000000000",
        "1787399920624159277"
      ],
      "currentFull11": [
        "2049",
        "1665",
        "41471",
        "0",
        "0",
        "1",
        "7",
        "0",
        "1795989802797258286",
        "1713791283000000000",
        "1787399920624159277"
      ],
      "targetBase64": "dXNyL2xpYg==",
      "targetBytes": 7,
      "targetSHA256": "bb40df61b3e0947109adb2e4d4ec41261d2c50580463391f34d67b5f30712176"
    },
    {
      "path": "/usr/bin/as",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "27693",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795880060492340450",
        "1795561426000000000",
        "1795761442597645601"
      ],
      "currentFull11": [
        "2049",
        "27693",
        "41471",
        "0",
        "0",
        "1",
        "20",
        "0",
        "1795990780555007847",
        "1795561426000000000",
        "1795761442597645601"
      ],
      "targetBase64": "YWFyY2g2NC1saW51eC1nbnUtYXM=",
      "targetBytes": 20,
      "targetSHA256": "540cec85f2e8fc08497a341c6c53e792d0527a3948330964cf8da07e70af31be"
    },
    {
      "path": "/usr/lib/aarch64-linux-gnu/libzstd.so.1",
      "kind": "symlink",
      "originalFull11": [
        "2049",
        "4888",
        "41471",
        "0",
        "0",
        "1",
        "16",
        "0",
        "1795903408157781731",
        "1723170802000000000",
        "1787399920899168690"
      ],
      "currentFull11": [
        "2049",
        "4888",
        "41471",
        "0",
        "0",
        "1",
        "16",
        "0",
        "1795989885364744326",
        "1723170802000000000",
        "1787399920899168690"
      ],
      "targetBase64": "bGlienN0ZC5zby4xLjUuNQ==",
      "targetBytes": 16,
      "targetSHA256": "47219504e8c0116b3b30e7b3b7b4b38277b4156ea7e9167f13b95bc4803d89a3"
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
    },
    {
      "path": "/usr/libexec",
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
      ]
    },
    {
      "path": "/usr/libexec/gcc",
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
      ]
    },
    {
      "path": "/usr/libexec/gcc/aarch64-linux-gnu",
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
      ]
    },
    {
      "path": "/usr/libexec/gcc/aarch64-linux-gnu/13",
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
      ]
    }
  ]
}
'''
PAYLOAD_PIN = {"gitBlob":"7d143da05466dc2a2cf1a02038de13cc12af8553","bytes":13109,"sha256":"ddd8636175748e1b71e894f0bc3dfcdd42fcb3d9f5e73dcffb01fc9dc62eb2b5"}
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
    need(type(count) is int and 0<count<=65536 and READ_CALLS<624 and
         READ_REQUESTED+count<=39813945,"prospective exact nine-file streaming/EOF bound")
    READ_REQUESTED+=count
    READ_CALLS+=1
    value=counted(os.read,fd,count)
    READ_BYTES+=len(value)
    need(READ_BYTES<=39813945,"nine exact payloads plus at most nine EOF probe bytes")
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

out={"schema":"pinkha-gnu7-fixed-changed-filelink13-byte-witness-v1","status":"FAIL",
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
         "exact immutable received changed-thirteen projection")
    payload=json.loads(raw)
    need(set(payload)=={"schema","originalCurrentRows","current66","current66RootQualification",
         "current23","current23RootQualification","originalExpectationPreserved",
         "files","filePayloadBytes","symlinks","symlinkTargetBytes",
         "currentFull11RequiredExactly","currentReadlinkMayNotIgnoreAtime",
         "noUnchangedFileOrSymlinkPayloadReads","noGNUOrOriginalNineteenReplay",
         "rows","ancestors"} and
         payload["schema"]=="pinkha-gnu7-exact-changed-nine-file-four-link-byte-witness-inputs-v1" and
         all(payload[key] is True for key in ("originalExpectationPreserved",
             "currentFull11RequiredExactly","currentReadlinkMayNotIgnoreAtime",
             "noUnchangedFileOrSymlinkPayloadReads","noGNUOrOriginalNineteenReplay")) and
         (payload["files"],payload["filePayloadBytes"],payload["symlinks"],
          payload["symlinkTargetBytes"])==(9,39813936,4,50),
         "closed exact original/current provenance and nine-plus-four scope")
    rows=payload["rows"]
    expected_paths=[
        "/usr/bin/aarch64-linux-gnu-as",
        "/usr/bin/python3.12",
        "/usr/lib/aarch64-linux-gnu/libisl.so.23.3.0",
        "/usr/lib/aarch64-linux-gnu/libmpc.so.3.3.1",
        "/usr/lib/aarch64-linux-gnu/libopcodes-2.42-system.so",
        "/usr/lib/aarch64-linux-gnu/libseccomp.so.2.5.5",
        "/usr/lib/aarch64-linux-gnu/libzstd.so.1.5.5",
        "/usr/libexec/gcc/aarch64-linux-gnu/13/cc1",
        "/usr/libexec/gcc/aarch64-linux-gnu/13/collect2",
        "/bin",
        "/lib",
        "/usr/bin/as",
        "/usr/lib/aarch64-linux-gnu/libzstd.so.1"]
    need(type(rows) is list and len(rows)==13 and
         [row["path"] for row in rows]==expected_paths and
         [row["kind"] for row in rows]==["file"]*9+["symlink"]*4,
         "only thirteen exact predetermined physical leaves")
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
                 0<row["bytes"]<=26761448 and row["bytes"]==int(wanted[6]) and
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
    need(sum(row["bytes"] for row in rows[:9])==39813936 and
         sum(row["targetBytes"] for row in rows[9:])==50,
         "exact complete nine-file/four-target byte declarations")
    parent_rows=payload["ancestors"]
    need(type(parent_rows) is list and len(parent_rows)==9 and
         [row["path"] for row in parent_rows]==[
             "/",
             "/usr",
             "/usr/bin",
             "/usr/lib",
             "/usr/lib/aarch64-linux-gnu",
             "/usr/libexec",
             "/usr/libexec/gcc",
             "/usr/libexec/gcc/aarch64-linux-gnu",
             "/usr/libexec/gcc/aarch64-linux-gnu/13"],
         "only the nine physically necessary accepted-current ancestors")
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
        need(actual["full11"]==row["currentFull11"],"all thirteen current leaves admitted before payload")
        out["rows"].append({"path":row["path"],"kind":row["kind"],
            "originalFull11":list(row["originalFull11"]),
            "currentFull11":list(row["currentFull11"]),
            "initialFull11Exact":True,"freshWholeHash":None,"freshTarget":None,
            "finalFull11Exact":False})
    need(set(ANCESTOR_OBSERVATIONS)==set(ANCESTORS),
         "all nine current ancestors joined before any payload")
    out["completedPasses"]=1
    for row,record in zip(rows,out["rows"]):
        check_time()
        actual=observe(row,True)
        if row["kind"]=="file":
            record["freshWholeHash"]=actual["freshWholeHash"]
        else:
            record["freshTarget"]=actual["freshTarget"]
    need(len(HASH_OBSERVATIONS)==9 and len(LINK_OBSERVATIONS)==4 and
         READ_BYTES==39813936 and READ_REQUESTED==39813945 and
         READ_CALLS<=624 and READLINK_CALLS==4 and TARGET_BYTES==50,
         "only nine complete file hashes and four exact original link targets")
    out["completedPasses"]=2
    for row,record in zip(rows,out["rows"]):
        need(observe(row,False)["full11"]==row["currentFull11"],
             "complete final thirteen-leaf metadata pass remains exactly current")
        record["finalFull11Exact"]=True
    out["completedPasses"]=3
    need(set(ANCESTOR_OBSERVATIONS)==set(ANCESTORS) and PEAK_FDS<=8,
         "exact nine ancestor paths and statically bounded eight owned descriptors")
    check_time()
    out["status"]="EXACT_CHANGED9_FILES4_TARGETS_VERIFIED_NO_GNU_REUSE_GRANT"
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
