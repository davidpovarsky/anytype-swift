#!/usr/bin/env python3
"""One new causal-window component: unchanged six methods, no native acceptance.

The root task owns dispatch. This controller owns exactly one unchanged f9
process group, a fresh tmpfs cache/work tree, and bounded ROOT evidence.
Default vet and CGO_ENABLED=1 remain. Only the admitted no-Cgo compiled graph
is qualified; metadata-derived ignored analyzer files are not a hermetic I/O
claim. A provisional receipt alone can never qualify this run.
"""
import ast
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import resource
import shlex
import signal
import stat
import struct
import sys
import time
import types

OUTPUT = Path("/var/lib/pinkha-w1-causal6-component-20261129-shm-attempt2")
PREP = Path("/var/lib/pinkha-w1-causal6-component-20261129-shm-preparation2")
BUILD = Path("/dev/shm/pinkha-w1-causal6-component-20261129-attempt2")
SOURCE = Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate")
SELF = PREP/'qualify_causal6.py'
CAPTURE_ROOT = Path('/var/lib/pinkha-w1-causal6-component-20261129-inputs827-1')
CAPTURE_PRIMARY = {'path':str(CAPTURE_ROOT/'source-inputs.json'),'bytes':1434344,'sha256':'161a2e8a0647633d214dc8f8800b0c23aea1a74aabece62fa0ec53edec011bc1'}
CAPTURE_TERMINAL = {'path':str(CAPTURE_ROOT/'terminal-candidate.json'),'bytes':1957,'sha256':'0a960587adf1327342de6b732fec41c7363204031cd70030228e6de61ea0ee7a'}
CONTROL_PINS = json.loads("{\"causal6_boundary.py\":{\"gitBlob\":\"fb66ed84a9c067d01a063c92fdff5703e1400d62\",\"bytes\":46938,\"sha256\":\"46b0c7b1a3953c8eb89dc6464b0da87d75a026cb3f9a5d2a273c59e4b6523d2c\"},\"owned_commands.py\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"capture-packet.json\":{\"gitBlob\":\"861a113344144117efea6cd24f1227d73123a6b3\",\"bytes\":807607,\"sha256\":\"50af6e250df0936ded4fad7d2e327136cde2daa4594a228ec792727c2ebd4d3a\"},\"source-closure.json\":{\"gitBlob\":\"1f1ee42e8c845c8e318b59c49817c013106c63d2\",\"bytes\":557444,\"sha256\":\"f461fbd37b2c2a0d6d0027c73aa1c5a230e6635af8dd9e0f73ac8b7e987fc6dd\"},\"compiler-model.json\":{\"gitBlob\":\"5bdd04fb7bff81e337db95ee66bb4ae7d518b9d0\",\"bytes\":852857,\"sha256\":\"6ad526a0176d15f045bd3e3c9679545b7fc36b9b20ada37d7f9d3f0d6de0775d\"},\"capture-original-tool.json\":{\"gitBlob\":\"142d3e8f99968dbc3386b228fb97f2de5c3ce09e\",\"bytes\":2456,\"sha256\":\"72e07a80fb9216f5e9dda0ee3a4674fe529691cc176e08a06c5ef364a8e53acb\"}}")
LOGICAL_ARGV = json.loads("[\"/mnt/development/toolchains/go1.27.4/go/bin/go\",\"test\",\"-json\",\"-x\",\"-work\",\"-count=1\",\"-p=1\",\"-parallel=1\",\"-timeout=60s\",\"-run\",\"^(TestNativeCausalWindowKeepsForeignParentIdentity|TestNativeCausalWindowRejectsIncompleteOrForgedJoins|TestNativeCausalWindowConcurrentEditorBehindForeignNode|TestNativeCausalWindowPermanentDeleteBehindForeignNode|TestNativeCausalWindowCannotInventActivationAncestry|TestNativeCausalWindowTransactionInputClosureAndBounds)$\",\"github.com/anyproto/any-sync-sdk/internal/structural\"]")
CHILD_ENV = json.loads("{\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CGO_ENABLED\":\"1\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"GOARCH\":\"arm64\",\"GOCACHE\":\"/dev/shm/pinkha-w1-causal6-component-20261129-attempt2/cache\",\"GOENV\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"256MiB\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"GOOS\":\"linux\",\"GOPROXY\":\"off\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOSUMDB\":\"off\",\"GOTMPDIR\":\"/dev/shm/pinkha-w1-causal6-component-20261129-attempt2/work\",\"GOTOOLCHAIN\":\"local\",\"GOWORK\":\"off\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"PYTHONDONTWRITEBYTECODE\":\"1\",\"TMPDIR\":\"/dev/shm/pinkha-w1-causal6-component-20261129-attempt2/work\",\"TZ\":\"UTC\",\"XDG_CACHE_HOME\":\"/dev/shm/pinkha-w1-causal6-component-20261129-attempt2/home/cache\",\"XDG_CONFIG_HOME\":\"/dev/shm/pinkha-w1-causal6-component-20261129-attempt2/home/config\",\"GOPATH\":\"/dev/shm/pinkha-w1-causal6-component-20261129-attempt2/gopath\"}")
PACKAGE = 'github.com/anyproto/any-sync-sdk/internal/structural'

ROOT_LIVE, ROOT_INITIAL, ROOT_CAP = 1073741824,1107296256,33554432
SHM_CAP, SHM_INITIAL, SHM_LIVE = 805306368,939524096,134217728
MEM_INITIAL, MEM_LIVE, RSS_CAP, COMBINED_CAP = 2952790016,1073741824,805306368,1879048192
PARENT_AS, CHILD_AS, FINAL_RESERVE = 268435456,4294967296,1048576
LOG_CAP, ROOT_ENTRIES, SHM_ENTRIES = 16777216,4096,20000
SHM_OWNER = [31,1,17407,0,0]
SHM_MOUNT_RAW = '37 30 0:31 / /dev/shm rw,nosuid,nodev shared:4 - tmpfs tmpfs rw,inode64'
START = time.monotonic()
DEADLINE = START+600
ABSOLUTE = START+660
B = None
OWNER = None
PHASE = 'before admission'
CREATED = []
DIRECTORIES = {}
CONTROL_RECORDS = {}
INPUT_AUDITS = []
LEDGER = []
RETAINED = []
SAMPLES = []
PEAKS = {'rootChargedBytes':0,'tmpfsChargedBytes':0,'groupRSSBytes':0,
         'parentRSSBytes':0,'combinedBytes':0}
PARENT_NS = None
PARENT_MOUNT_HASH = None
SHM_MOUNT = None
CAPTURE = None
CAPTURE_STDOUT = None
MODEL = None
MODEL_PACKAGES = {}
LAST_SAMPLE = None
OBSERVED_TEST_COUNTS = {'run':0,'pass':0,'packagePass':0}
OUTPUT_CREATED = False
BUILD_CREATED = False
PRIMARY = None
TERMINAL = None

def need(value, message):
    if not value:
        raise RuntimeError(message)

def now():
    need(time.monotonic() < DEADLINE and time.monotonic() < ABSOLUTE,
         'causal6 phase/absolute deadline')

def interrupted(number, _frame):
    raise RuntimeError('causal6 controller interrupted by '+str(number))

def identity(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def unique(pairs):
    result = {}
    for k,v in pairs:
        need(k not in result,'duplicate JSON key')
        result[k]=v
    return result

def parse(raw):
    def bad(value):
        raise RuntimeError('nonfinite JSON token '+value)
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,parse_constant=bad)

def physical(path, flags, mode=0o600):
    path = Path(path)
    need(path.is_absolute() and str(PurePosixPath(str(path))) == str(path) and
         '..' not in path.parts and '\\' not in str(path),'canonical physical path')
    if path == Path('/'):
        return os.open('/',flags|os.O_CLOEXEC|os.O_NOFOLLOW,mode)
    fd = os.open('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
    try:
        for part in path.parts[1:-1]:
            nxt = os.open(part,os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW,dir_fd=fd)
            os.close(fd)
            fd=nxt
        return os.open(path.name,flags|os.O_CLOEXEC|os.O_NOFOLLOW,mode,dir_fd=fd)
    finally:
        os.close(fd)

def metadata(path):
    fd=physical(path,os.O_PATH)
    try:
        return identity(os.fstat(fd))
    finally:
        os.close(fd)

def absent(path):
    try:
        metadata(path)
    except FileNotFoundError:
        return True
    return False

def read_whole(path, maximum, pin=None):
    now()
    fd=physical(path,os.O_RDONLY|os.O_NOATIME)
    try:
        before=identity(os.fstat(fd))
        need(stat.S_ISREG(before[2]) and before[5]==1 and 0<=before[6]<=maximum,
             'bounded single-link regular input '+str(path))
        if pin is not None:
            need(before[6]==pin['bytes'],'exact input size '+str(path))
        chunks,total=[],0
        while True:
            now()
            part=os.read(fd,min(65536,maximum+1-total))
            if not part:
                break
            total+=len(part)
            need(total<=maximum,'whole input bound')
            chunks.append(part)
        raw=b''.join(chunks)
        need(len(raw)==before[6] and identity(os.fstat(fd))==before and
             metadata(path)==before,'whole NOATIME input stable in all eleven fields')
        sha=hashlib.sha256(raw).hexdigest()
        if pin is not None:
            need(sha==pin['sha256'],'exact whole input SHA '+str(path))
            if 'gitBlob' in pin:
                need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                     ==pin['gitBlob'],'exact whole input Git blob '+str(path))
        return raw,{'path':str(path),'bytes':len(raw),'sha256':sha,'metadata':before}
    finally:
        os.close(fd)

def control(name,pin):
    path=PREP/name
    raw,row=read_whole(path,2097152,pin)
    need(row['metadata'][2:6]==[33152,0,0,1],'owned 0600 source/control')
    CONTROL_RECORDS[str(path)]=row
    return raw

def pin3(row):
    return {key:row[key] for key in ('path','bytes','sha256')}

def owner5(path):
    return metadata(path)[:5]

def current_parent():
    return B.process_identity(os.getpid())

def memory_available():
    raw=B.proc_read('/proc/meminfo')
    rows=[line for line in raw.splitlines() if line.startswith('MemAvailable:')]
    need(len(rows)==1,'one actual memory availability')
    fields=rows[0].split()
    need(len(fields)==3 and fields[1].isdigit() and fields[2]=='kB','memory units')
    return int(fields[1])*1024

def rss(pid):
    raw=B.proc_read('/proc/'+str(pid)+'/statm').split()
    need(len(raw)>=2 and raw[1].isdigit(),'current RSS pages')
    return int(raw[1])*os.sysconf('SC_PAGE_SIZE')

def group_rss():
    # f9 retains the leader unreaped. After its exit code/absence is recorded,
    # do not consult that historical numeric ID again.
    if not LEDGER or LEDGER[-1].get('pid') is None:
        return 0,0
    row=LEDGER[-1]
    if row.get('exitCode') is not None or row.get('processGroupAbsent'):
        return 0,0
    leader=row['pid']
    current=B.process_identity(leader)
    need(current['ppid']==os.getpid() and current['pgid']==leader and current['sid']==leader,
         'current unreaped f9 leader is owned by this controller')
    total,members,count=0,0,0
    began=time.monotonic()
    with os.scandir('/proc') as entries:
        for entry in entries:
            if not entry.name.isdecimal():
                continue
            count+=1
            need(count<=200000 and time.monotonic()-began<5,'bounded live owned-group RSS census')
            try:
                raw=B.proc_read('/proc/'+entry.name+'/stat')
                end=raw.rfind(') ')
                need(end>0,'current process metadata')
                fields=raw[end+2:].split()
                need(len(fields)>=22,'complete process metadata')
                if int(fields[2]) != leader:
                    continue
                need(int(fields[3])==leader,'owned process session')
                total+=rss(int(entry.name))
                members+=1
            except (FileNotFoundError,ProcessLookupError):
                continue
    return total,members

def census(root,maximum,required_owner=None,stable=False):
    if absent(root):
        return {'entries':0,'files':0,'directories':0,'chargedBytes':0,'logicalBytes':0}
    count=files=dirs=charged=logical=0
    pending=[str(root)]
    began=time.monotonic()
    device=None
    while pending:
        now()
        need(time.monotonic()-began<5,'bounded owned allocation census time')
        path=pending.pop()
        try:
            fd=physical(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        except FileNotFoundError:
            need(not stable,'final owned directory disappeared')
            continue
        try:
            before=identity(os.fstat(fd))
            if device is None:
                device=before[0]
                if required_owner is not None:
                    need(before[:5]==required_owner,'same owned allocation root')
            need(before[0]==device and stat.S_ISDIR(before[2]) and
                 before[3:5]==[0,0] and stat.S_IMODE(before[2])==0o700,
                 'private ordinary owned directory')
            count+=1;dirs+=1
            need(count<=maximum,'owned entry cap before discovery')
            charged+=max(before[6],before[7]*512);logical+=before[6]
            with os.scandir(fd) as entries:
                for item in entries:
                    now()
                    need(count+len(pending)<maximum,'owned entry cap during discovery')
                    need(item.name not in ('.','..') and '/' not in item.name,'ordinary owned child name')
                    try:
                        st=os.stat(item.name,dir_fd=fd,follow_symlinks=False)
                    except FileNotFoundError:
                        need(not stable,'final owned file disappeared')
                        continue
                    need(st.st_dev==device and st.st_uid==st.st_gid==0,'same owned device and identity')
                    child=path+'/'+item.name
                    if stat.S_ISDIR(st.st_mode):
                        pending.append(child)
                    else:
                        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1,
                             'ordinary owned file, no link/special/whiteout')
                        count+=1;files+=1
                        need(count<=maximum,'owned entry cap')
                        charged+=max(st.st_size,st.st_blocks*512);logical+=st.st_size
            if stable:
                need(identity(os.fstat(fd))==before and metadata(path)==before,
                     'final owned directory stable during census')
        finally:
            os.close(fd)
    return {'entries':count,'files':files,'directories':dirs,
            'chargedBytes':charged,'logicalBytes':logical}

def root_charge(stable=False):
    a=census(PREP,ROOT_ENTRIES,PREP_OWNER,stable)
    b=census(OUTPUT,ROOT_ENTRIES,DIRECTORIES.get(str(OUTPUT)),stable)
    need(a['entries']+b['entries']<=ROOT_ENTRIES,'combined ROOT entry cap')
    return a['chargedBytes']+b['chargedBytes']

def resources(initial=False,stable=False,retain=True):
    now()
    root=os.statvfs('/')
    shm=os.statvfs('/dev/shm')
    dev=os.statvfs('/mnt/development')
    need(owner5('/dev/shm')==SHM_OWNER,'unchanged shared tmpfs physical owner')
    mounts=B.mountinfo()
    actual=B.containing_mount(mounts,str(BUILD))
    need(actual==SHM_MOUNT,'unchanged parent tmpfs mount; no global remount')
    root_bytes=root.f_bavail*root.f_frsize
    shm_bytes=shm.f_bavail*shm.f_frsize
    mem=memory_available()
    root_used=root_charge(stable)
    tmp=census(BUILD,SHM_ENTRIES,DIRECTORIES.get(str(BUILD)),stable)
    group,members=group_rss()
    parent=rss(os.getpid())
    combined=tmp['chargedBytes']+group+parent
    current={'rootFreeBytes':root_bytes,'developmentFreeBytes':dev.f_bavail*dev.f_frsize,
             'tmpfsAvailableBytes':shm_bytes,'tmpfsAvailableInodes':shm.f_favail,
             'MemAvailableBytes':mem,'rootChargedBytes':root_used,
             'tmpfsChargedBytes':tmp['chargedBytes'],'tmpfsEntries':tmp['entries'],
             'groupRSSBytes':group,'groupMembers':members,'parentRSSBytes':parent,
             'combinedBytes':combined,'seconds':time.monotonic()-START}
    for key in PEAKS:
        PEAKS[key]=max(PEAKS[key],current[key])
    if retain and (not SAMPLES or current['seconds']-SAMPLES[-1]['seconds']>=5):
        need(len(SAMPLES)<140,'bounded resource samples')
        SAMPLES.append(current)
    global LAST_SAMPLE
    LAST_SAMPLE=current
    need(root_bytes >= (ROOT_INITIAL if initial else ROOT_LIVE),'ROOT original free-space gate')
    need(root_used <= ROOT_CAP-(FINAL_RESERVE if PHASE not in ('final retention','failure retention') else 0),
         'combined ROOT source/evidence allocation cap and reserved final receipts')
    need(shm_bytes >= (SHM_INITIAL if initial else SHM_LIVE),'tmpfs shared free-space gate')
    need(shm.f_favail >= (24096 if initial else 4096),'tmpfs shared inode gate')
    need(tmp['chargedBytes']<=SHM_CAP,'owned tmpfs allocation cap')
    need(mem >= (MEM_INITIAL if initial else MEM_LIVE),'original memory free-space gate')
    need(group<=RSS_CAP and combined<=COMBINED_CAP,'individual/combined sampled memory gate')
    path=OUTPUT/'command'/'original.log'
    if not absent(path):
        need(metadata(path)[6]<=LOG_CAP,'original log16MiB cap')
    return current

def observe():
    try:
        resources()
        return None
    except BaseException as error:
        return type(error).__name__+': '+str(error)[:2048]

def mkdir_owned(path):
    global OUTPUT_CREATED,BUILD_CREATED
    now()
    path=Path(path)
    need(path==OUTPUT or path==BUILD or str(path).startswith(str(BUILD)+'/') or
         str(path).startswith(str(OUTPUT)+'/'),'closed owned directory creation')
    need(absent(path),'exclusive new owned directory')
    resources()
    if path == BUILD or str(path).startswith(str(BUILD)+'/'):
        v=os.statvfs('/dev/shm')
        need(v.f_bavail*v.f_frsize>=SHM_LIVE+65536 and
             census(BUILD,SHM_ENTRIES,DIRECTORIES.get(str(BUILD)))['chargedBytes']+65536<=SHM_CAP,
             'reserve next owned tmpfs directory before effect')
    else:
        v=os.statvfs('/')
        reserve=0 if PHASE in ('final retention','failure retention') else FINAL_RESERVE
        need(v.f_bavail*v.f_frsize>=ROOT_LIVE+65536+reserve and
             root_charge()+65536+reserve<=ROOT_CAP,
             'reserve next owned ROOT directory before effect')
    parent=physical(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        os.mkdir(path.name,0o700,dir_fd=parent)
        CREATED.append(str(path))
        fd=physical(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            os.fchown(fd,0,0);os.fchmod(fd,0o700);os.fsync(fd)
            row=identity(os.fstat(fd))
            need(row[3:5]==[0,0] and stat.S_IMODE(row[2])==0o700,'owned new directory mode')
            DIRECTORIES[str(path)]=row[:5]
        finally:
            os.close(fd)
        os.fsync(parent)
    finally:
        os.close(parent)
    if path==OUTPUT:
        OUTPUT_CREATED=True
    if path==BUILD:
        BUILD_CREATED=True

def write_new(path,raw,maximum=4194304,failure=False):
    now()
    path=Path(path)
    need(str(path).startswith(str(OUTPUT)+'/') and type(raw) is bytes and len(raw)<=maximum,
         'bounded owned new artifact')
    need(absent(path),'never overwrite retained evidence')
    allocation=((len(raw)+4095)//4096)*4096
    reserve=0 if PHASE in ('final retention','failure retention') else FINAL_RESERVE
    current=root_charge()
    available=os.statvfs('/').f_bavail*os.statvfs('/').f_frsize
    need(current+allocation+65536+reserve<=ROOT_CAP and
         available>=ROOT_LIVE+allocation+65536+reserve,'reserve encoded evidence before effect')
    if not failure:
        resources()
    else:
        need(memory_available()>=MEM_LIVE,'failure retention memory live floor')
    parent=physical(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    fd=None
    try:
        fd=os.open(path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=parent)
        CREATED.append(str(path))
        os.fchown(fd,0,0);os.fchmod(fd,0o600)
        offset=0
        while offset<len(raw):
            now()
            remaining=((len(raw)-offset+4095)//4096)*4096
            v=os.statvfs('/')
            need(v.f_bavail*v.f_frsize>=ROOT_LIVE+remaining+65536+reserve,
                 'remaining encoded artifact and floor before write')
            count=os.write(fd,raw[offset:offset+65536])
            need(count>0,'positive evidence write')
            offset+=count
        os.fsync(fd)
        os.close(fd);fd=None
        os.fsync(parent)
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parent)
    actual,pin=read_whole(path,maximum)
    need(actual==raw and pin['metadata'][2:6]==[33152,0,0,1],'full durable owned artifact readback')
    need(root_charge()<=ROOT_CAP and os.statvfs('/').f_bavail*os.statvfs('/').f_frsize>=ROOT_LIVE,
         'ROOT caps after artifact allocation')
    if not failure:
        resources()
    RETAINED.append(pin)
    return pin

def save(path,value):
    return write_new(path,canonical(value),1048576)

def digest(path):
    return read_whole(path,LOG_CAP)[1]['sha256']

def qualify_delta_evidence(cap,term,out,packet,rows):
    need(cap['retainedByteEvidence']==packet['retainedByteEvidence'],
         'exact retained byte-evidence lineage')
    delta=cap['deltaAdmission']
    evidence=packet['retainedByteEvidence']
    expected_controls=[evidence['primary'],evidence['terminal'],
                       packet['sdkStagedModeAuthority']['actualStagedAudit']]
    recorded=delta['provenanceControls']
    need(type(recorded) is list and len(recorded)==3 and recorded==term['provenanceControls'] and
         len({row['path'] for row in recorded})==3,'complete exact provenance control records')
    records={row['path']:row for row in recorded}
    bodies=[]
    control_bytes=0
    for wanted in expected_controls:
        now()
        got=records.get(wanted['path'])
        need(got is not None and all(got.get(k)==wanted[k] for k in ('path','bytes','sha256','gitBlob')),
             'pinned provenance control declaration')
        raw,current=read_whole(wanted['path'],1048576,wanted)
        need(current['metadata']==got['identity'],'current provenance full eleven fields')
        need(current['metadata'][2:6]==[33152,0,0,1],'preserved private provenance file')
        CONTROL_RECORDS[wanted['path']]=current
        control_bytes+=len(raw)
        bodies.append(parse(raw))
    baseline,baseline_terminal,audit=bodies
    need(control_bytes<=2097152 and control_bytes==delta['provenanceControlBytesRead']==
         term['provenanceControlBytesRead']==out['provenanceControlBytesRead'],
         'exact bounded provenance byte accounting')
    need(baseline['schema']=='pinkha-causal6-source-tool-byte-capture-v1' and
         baseline['status']=='PROVISIONAL_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_FINAL_STDOUT' and
         baseline_terminal['schema']=='pinkha-causal6-source-tool-capture-terminal-v1' and
         pin3(baseline_terminal['primary'])==pin3(evidence['primary']),
         'actual predecessor remains provisional and fully byte-pinned')
    prior={r['path']:r for r in baseline['inputs']}
    need(len(prior)==len(baseline['inputs'])==2101,'unique historical input evidence')
    need(audit['schema']=='pinkha-sdk827-metadata-exact-source-audit-v1' and
         audit['currentSDK827Map']==packet['sourceMap']==audit['finalSDK827Map'],
         'actual complete current source map')
    staged={r['path']:r for r in audit['staged']}
    need(len(staged)==len(audit['staged'])==827,'all current staged source rows')
    need(cap['includeClosure']==baseline['includeClosure'] and
         cap['headerDirectory']['names']==baseline['headerDirectory']['names']==packet['retainedHeaderNames'],
         'whole66-edge/67-visited prior assembly proof remains exact')
    fields=['dev','ino','mode','uid','gid','nlink','size','blocks','atime_ns','mtime_ns','ctime_ns']
    fresh,reused,refreshed,fresh_bytes,reused_bytes,sdk_count=0,0,0,0,0,0
    for path,row in rows.items():
        now()
        current=row['identity']
        need(type(current) is list and len(current)==11 and
             all(type(x) is int and x>=0 for x in current),'complete exact current input identity')
        mode=row['byteAdmission']
        old=prior.get(path)
        if mode=='RETAINED_BYTE_PIN_CURRENT_FULL11_EXACT':
            need(old is not None and current==old['identity'] and
                 row['bytes']==old['bytes'] and row['sha256']==old['sha256'] and
                 row['payloadBytesRead']==0 and 'previousIdentity' not in row and
                 'changedMetadataFields' not in row,'full11 retained byte-evidence reuse')
            reused+=1;reused_bytes+=row['bytes']
        else:
            need(mode=='FRESH_WHOLE_HASH' and row['payloadBytesRead']==row['bytes'],
                 'fresh complete input hash accounting')
            fresh+=1;fresh_bytes+=row['bytes']
            if old is not None:
                changed=[fields[i] for i in range(11) if current[i]!=old['identity'][i]]
                need(changed and row['previousIdentity']==old['identity'] and
                     row['changedMetadataFields']==changed and row['bytes']==old['bytes'] and
                     row['sha256']==old['sha256'] and
                     stat.S_IMODE(current[2])==stat.S_IMODE(old['identity'][2]),
                     'changed metadata has complete fresh same-byte admission')
                refreshed+=1
            else:
                need('previousIdentity' not in row and 'changedMetadataFields' not in row,
                     'new physical input has no fabricated prior identity')
        if old is not None:
            need(row['retainedByteReceiptSHA256']==evidence['primary']['sha256'],
                 'exact original whole-byte evidence pin')
        if row['role']=='sdk-composition':
            sdk_count+=1
            origin=staged.get(path)
            current10=current[:7]+current[8:]
            need(origin is not None and old is None and mode=='FRESH_WHOLE_HASH' and
                 row['bytes']==origin['bytes'] and row['sha256']==origin['sha256'] and
                 current10[:7]+current10[8:]==origin['identity'][:7]+origin['identity'][8:] and
                 row['historicalStagedIdentity10']==origin['identity'] and
                 row['historicalStageChangedFields']==(['atime_ns'] if current10[7]!=origin['identity'][7] else []) and
                 row['freshWholeHashAndCurrentFull11Required'] is True,
                 'fresh current SDK full11 is distinct from historical producer10')
    wanted={'freshWholeHashInputs':fresh,'retainedBytePinInputs':reused,
            'changedMetadataRehashedInputs':refreshed}
    for key,count in wanted.items():
        need(type(delta[key]) is int and delta[key]==term[key]==out[key]==count,
             'exact actual delta input count '+key)
    need(fresh+reused==len(rows) and sdk_count==827 and fresh>=827 and
         fresh_bytes==cap['payloadBytesRead']==delta['freshPayloadBytesRead']==term['payloadBytesRead']==out['payloadBytesRead'] and
         reused_bytes==delta['retainedBytePinsRevalidatedBytes']==term['retainedBytePinsRevalidatedBytes']==out['retainedBytePinsRevalidatedBytes'] and
         fresh_bytes+reused_bytes==delta['aggregateAdmittedInputBytes']<=packet['limits']['maximumPayloadBytes'],
         'whole delta byte/count conservation under original cap')
    for key in ('allNewSDKFilesFreshWholeHashes','currentFull11IncludesAtime',
                'historicalStage10AtimeIsNotReusedByteAuthority','exactPriorIncludeProofReproduced'):
        need(delta.get(key) is True,'complete current delta evidence '+key)
    need(out['allProvenanceControlsFinalFull11Exact'] is True,
         'original successful capture qualified all current provenance metadata')
    return {'schema':'pinkha-causal6-current827-delta-admission-v1',
            'sourceComposition':827,'knownInputs':2132,'observedInputs':len(rows),
            'freshWholeHashInputs':fresh,'retainedBytePinInputs':reused,
            'changedMetadataRehashedInputs':refreshed,'freshPayloadBytesRead':fresh_bytes,
            'retainedBytePinsRevalidatedBytes':reused_bytes,'provenanceControls':recorded,
            'everyCurrentIdentityFull11':True,'noHistoricalAtimeExceptionForCurrentEquality':True}

def capture_admission(packet):
    raw,primary=read_whole(CAPTURE_PRIMARY['path'],2097152,CAPTURE_PRIMARY)
    cap=parse(raw)
    terminal_raw,terminal=read_whole(CAPTURE_TERMINAL['path'],65536,CAPTURE_TERMINAL)
    term=parse(terminal_raw)
    original=parse(control('capture-original-tool.json',CONTROL_PINS['capture-original-tool.json']))
    need(type(original) is dict and original.get('ok') is True and
         type(original.get('returncode')) is int and original['returncode']==0 and
         original.get('interpreter')=='python3' and original.get('sudo') is False and
         original.get('cleanup') is True and not any(original.get(k) for k in
             ('error','truncated','output_truncated','completion_error','completion_errors')),
         'actual original successful nontruncated capture tool response')
    expected_command=['python3','-c',
        "import runpy, sys; sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name='__main__')",
        cap['producerSource']['path'],'--source-bytes','1123377','--source-sha256',
        '5b5efdee4c08f9d6d4aa9cac20e548f89895c57ba3dac2d037c589baed42414e',
        '--source-git-blob','bca2fbf50baefb2091e0979b1716b152dbe32271']
    need(original.get('command')==expected_command and original.get('cwd')=='/mnt/development/projects',
         'original actual capture invocation')
    lines=original['output'].splitlines()
    need(len(lines)==1,'one complete original capture qualification line')
    out=parse(lines[0].encode())
    need(out['schema']=='pinkha-causal6-sdk827-delta-source-tool-capture-qualified-stdout-v1' and
         out['status']=='PASS_READONLY_CAUSAL6_SDK827_DELTA_CAPTURE_NO_COMPILER',
         'qualified original capture outcome')
    need(cap['schema']=='pinkha-causal6-sdk827-delta-source-tool-byte-capture-v1' and
         cap['status']=='PROVISIONAL_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_FINAL_STDOUT' and
         term['schema']=='pinkha-causal6-sdk827-delta-source-tool-capture-terminal-v1' and
         term['status']=='CANDIDATE_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_QUALIFIED_STDOUT',
         'preserved provisional receipt protocol')
    for value,wanted in ((out['primary'],primary),(term['primary'],primary),
                         (out['terminalCandidate'],terminal)):
        need(pin3(value)==pin3(wanted) and value['identity']==wanted['metadata'],
             'whole primary/terminal original stdout metadata join')
    need(out['outputRoot']==str(CAPTURE_ROOT) and
         owner5(CAPTURE_ROOT)==[2049,2900618,16832,0,0] and
         out['outputRootIdentity'][:5]==owner5(CAPTURE_ROOT),'original capture output owner')
    for key,count in (('knownInputs',2132),('observedInputCount',2141),('sourceCompositionFiles',827),
                      ('directCompilationFiles',1330),('uniqueSourceFiles',2114),
                      ('supportingHeaderFiles',1),('goToolFiles',5),('moduleMetadataFiles',12),
                      ('payloadBytesRead',7741799)):
        need(type(cap[key]) is int and cap[key]==count,'fixed admitted '+key)
    for key in ('allExpectedSourceBytesExact','allInputMetadataExactBeforeAndAfterAdmission',
                'allFinalInputMetadataExact','noOutsideClosureExpansion'):
        need(cap[key] is True,'source capture affirmative '+key)
    for key in ('compilerInvocations','testMethodsExecuted','childrenStarted'):
        need(cap[key]==out[key]==0,'capture has no execution credit')
    need(cap['cacheMutation'] is False and cap['futureTestGrant'] is False and
         cap['hermeticResolverIOClaim'] is False and
         out['allRetainedArtifactsExact'] is True and term['allFinalInputMetadataExact'] is True,
         'limited qualified source scope')
    for key in ('proposal','closure','sourceMap','sourceBundle','metadataBasis',
                'sdkStagedModeAuthority','transitiveHeaderAuthority','retainedByteEvidence'):
        need(cap[key]==packet[key],'current capture packet lineage '+key)
    rows={r['path']:r for r in cap['inputs']}
    need(len(rows)==len(cap['inputs'])==2141,'closed unique captured paths')
    for r in packet['files']:
        got=rows[r['path']]
        need(got['role']==r['role'] and got['expectedBytes']==r.get('expectedBytes') and
             got['expectedSHA256']==r.get('expectedSHA256') and
             got['expectedMode']==r.get('expectedMode'),'declared input attributes')
        if r.get('expectedBytes') is not None:
            need(got['bytes']==r['expectedBytes'],'current known byte count')
        if r.get('expectedSHA256') is not None:
            need(got['sha256']==r['expectedSHA256'],'current known whole hash')
    optional=set(packet['optionalFiles'])
    header=cap['headerDirectory']
    expected=set(r['path'] for r in packet['files']) | (optional-set(cap['optionalAbsences'])) | {
        header['path']+'/'+name for name in header['names']}
    need(set(rows)==expected and set(cap['optionalAbsences'])<=optional,
         'exact fixed plus optional/header observations')
    need(len(cap['includeClosure']['edges'])==66,'qualified finite assembly include closure')
    delta=qualify_delta_evidence(cap,term,out,packet,rows)
    need(delta['freshWholeHashInputs']==829 and delta['retainedBytePinInputs']==1312 and
         delta['changedMetadataRehashedInputs']==2 and delta['freshPayloadBytesRead']==7741799 and
         delta['retainedBytePinsRevalidatedBytes']==77050084,
         'exact actual current capture fresh/reused byte-evidence counters')
    CONTROL_RECORDS[primary['path']]=primary
    CONTROL_RECORDS[terminal['path']]=terminal
    return cap,out

def input_metadata_audit(label):
    now()
    for row in CAPTURE['inputs']:
        need(metadata(row['path'])==row['identity'],'captured input full eleven fields '+row['path'])
    for row in CAPTURE['roots'].values():
        need(metadata(row['path'])==row['identity'],'captured canonical source root')
    # The original upload of the capture script was a temporary control input
    # and was removed by the successful tool's cleanup. Reuse only the captured
    # ancestor rows needed by actual compiler/source/header/optional inputs.
    required_ancestors=set()
    current_paths=[r['path'] for r in CAPTURE['inputs']]+CAPTURE['optionalAbsences']+[
        r['path'] for r in CAPTURE['roots'].values()]+[CAPTURE['headerDirectory']['path']]
    for path in current_paths:
        required_ancestors.update(str(p) for p in Path(path).parents)
    for path in required_ancestors:
        expected=CAPTURE['parentOwnerIdentities'][path]
        need(owner5(path)==expected,'captured physical source ancestor')
    for path in CAPTURE['optionalAbsences']:
        need(absent(path),'fixed absent optional source remains absent')
    h=CAPTURE['headerDirectory']
    fd=physical(h['path'],os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        names=[]
        with os.scandir(fd) as entries:
            for entry in entries:
                now();need(len(names)<32,'bounded exact header names')
                names.append(entry.name)
        need(sorted(names)==h['names'] and identity(os.fstat(fd))==h['identity'],
             'all source header names and full identity')
    finally:
        os.close(fd)
    for path,row in CONTROL_RECORDS.items():
        need(metadata(path)==row['metadata'],'current source/control full metadata '+path)
    result={'phase':label,'inputs':2141,'allElevenFieldsExact':True,
            'optionalAbsences':len(CAPTURE['optionalAbsences']),
            'controlCount':len(CONTROL_RECORDS),'sourcePayloadBytesRehashed':0}
    INPUT_AUDITS.append(result)
    return result

def base_package(value):
    need(type(value) is str,'package identity string')
    return value.split(' [',1)[0]

def generated_path(path,work,allow_cache=True):
    path=os.path.normpath(path)
    need(path.startswith(str(BUILD)+'/') and '..' not in Path(path).parts,
         'generated input stays in fresh owned build')
    if path.startswith(work+'/'):
        return path
    need(allow_cache and re.fullmatch(re.escape(str(BUILD/'cache'))+
         r'/[0-9a-f]{2}/[0-9a-f]{64}-d',path),'only a fresh private cache data entry')
    return path

def generated_read(path,maximum=2097152):
    raw,pin=read_whole(path,maximum)
    need(pin['metadata'][0]==SHM_OWNER[0] and pin['metadata'][3:6]==[0,0,1],
         'same private ordinary generated input')
    return raw,pin

def keep_generated(path,work,proofs):
    path=Path(path)
    rel=path.relative_to(Path(work))
    need(len(rel.parts)<=3 and all(re.fullmatch(r'[A-Za-z0-9_.-]+',s) for s in rel.parts),
         'bounded generated proof path')
    raw,pin=generated_read(path,ROOT_CAP)
    name='__'.join(rel.parts)
    output=OUTPUT/'build-proof'/name
    retained=write_new(output,raw,ROOT_CAP)
    proofs.append({'original':pin,'retained':retained})
    return raw

def admit_global_build_prelude(event, record_number, completed, work, work_parent):
    """Return immutable next state for the two observed background records.

    The caller binds work_parent to its admitted owned GOTMPDIR, increments
    record_number for every actual JSON Action event, and requires completed==2
    before every nonempty-package event and at end of the complete original log.
    Nonempty package identities remain an independent exact-variant gate.
    """
    need(type(record_number) is int and type(completed) is int and
         completed in (0, 1) and record_number == completed + 1,
         'global build prelude occurs only as the first two JSON events')
    need(type(work_parent) is str and work_parent.startswith('/') and
         len(work_parent) <= 4096 and '\\' not in work_parent and
         '\0' not in work_parent and
         all(p not in ('', '.', '..') for p in work_parent.split('/')[1:]),
         'caller supplies its exact canonical owned work parent')
    need(type(event) is dict and
         set(event) == {'ImportPath', 'Action', 'Output'} and
         event['ImportPath'] == '' and event['Action'] == 'build-output' and
         type(event['Output']) is str,
         'closed genuine background build-output record')
    pattern = re.escape(work_parent) + r'/go-build[0-9]+'
    if completed == 0:
        need(work is None and
             re.fullmatch('WORK=' + pattern + '\n', event['Output']) is not None,
             'one exact fresh owned WORK declaration')
        return 1, event['Output'][5:-1]
    need(type(work) is str and re.fullmatch(pattern, work) is not None and
         event['Output'] == 'mkdir -p $WORK/b001/\n',
         'one exact generated test-directory prelude after WORK')
    return 2, work

def displayed_source_path(value,cwd):
    need(type(value) is str and type(cwd) is str and len(value)<=4096 and
         '\\' not in value and '\0' not in value and
         '..' not in PurePosixPath(value).parts,
         'bounded canonical displayed source path')
    if value.startswith('/'):
        need(str(PurePosixPath(value))==value,'canonical absolute displayed source')
        return value
    need(value.startswith('./') and value=='./'+str(PurePosixPath(value)),
         'only the actual ShowCmd current-directory abbreviation')
    return str(Path(cwd)/value)

def parse_events_and_trace(raw):
    need(len(raw)<=LOG_CAP and b'\0' not in raw,'bounded textual original Go log')
    selected=MODEL['selected']['parents']
    runs=[];passes=[];package_pass=0;package_start=0;trace=[];records=0
    variants={row['id'] for row in MODEL['packages']}|{PACKAGE}
    prelude_completed=0;prelude_work=None
    for line in raw.decode('utf-8').splitlines():
        now()
        need(len(line.encode())<=1048576,'bounded original log line')
        obj=None
        if line.startswith('{"'):
            try:
                value=parse(line.encode())
                if type(value) is dict and 'Action' in value:
                    obj=value
            except (ValueError,UnicodeError):
                pass
        if obj is None:
            trace.append(line)
            continue
        records+=1
        need(records<=20000,'bounded original Go JSON event records')
        action=obj['Action']
        package=obj.get('Package',obj.get('ImportPath'))
        need(not ('Package' in obj and 'ImportPath' in obj),
             'one actual event package identity field')
        if package=='':
            prelude_completed,prelude_work=admit_global_build_prelude(
                obj,records,prelude_completed,prelude_work,str(BUILD/'work'))
            trace.extend(obj['Output'].splitlines())
            continue
        need(prelude_completed==2 and type(package) is str and package in variants,
             'only exact frozen variants after the complete global build prelude')
        test=obj.get('Test')
        need(action not in ('fail','skip','pause','cont','build-fail') and
             not obj.get('FailedBuild'),'zero failures/skips/changed test concurrency')
        if test is not None:
            need(package==PACKAGE and test in selected and '/' not in test,
                 'only the six exact parents, no old reducers/children')
            if action=='run':
                need(test not in runs,'one run per selected method')
                runs.append(test)
                OBSERVED_TEST_COUNTS['run']=len(runs)
            elif action=='pass':
                need(test in runs and test not in passes,'one observed pass after run')
                passes.append(test)
                OBSERVED_TEST_COUNTS['pass']=len(passes)
            else:
                need(action=='output','closed test event action')
        elif action=='pass':
            need(package==PACKAGE,'one selected package result')
            package_pass+=1
            OBSERVED_TEST_COUNTS['packagePass']=package_pass
        elif action=='start':
            need(package==PACKAGE,'one selected package start')
            package_start+=1
        elif action=='build-output':
            need(type(obj.get('Output')) is str,'actual build output text')
            trace.extend(obj['Output'].splitlines())
        else:
            need(action in ('output','build-start','build-end'),'known non-test action')
    need(prelude_completed==2,'both exact global build prelude records retained')
    need(sorted(runs)==sorted(selected) and sorted(passes)==sorted(selected) and
         package_pass==package_start==1,'six exact run/pass events and one package PASS')
    return trace,{'run':runs,'pass':passes,'selectedParents':6,'selectedChildren':0,
                  'oldReducerEvents':0,'failures':0,'skips':0,'packagePasses':1,
                  'originalJSONRecords':records,
                  'globalBuildPrelude':{'records':prelude_completed,'work':prelude_work},
                  'exactAdmittedVariantCount':len(variants)}

def trace_commands(lines):
    work=None;commands=[];heredoc=False;cwd=str(SOURCE)
    allowed_cwds={str(SOURCE)}|{r['dir'] for r in MODEL['packages']
                              if not r['generatedTestMain']}
    for line in lines:
        now()
        line=line.strip()
        if not line:
            continue
        if heredoc:
            if line=='EOF':
                heredoc=False
            continue
        if line.startswith('WORK='):
            candidate=line[5:]
            need(work is None and re.fullmatch(re.escape(str(BUILD/'work'))+
                 r'/go-build[0-9]+',candidate),'one fresh actual Go WORK directory')
            work=candidate
            continue
        if '<<' in line and line.startswith('cat '):
            need("EOF" in line and work is not None,'known internal source/config emission')
            heredoc=True
            continue
        if line.startswith('#'):
            continue
        if line[0] in '{[}"':
            # Pretty-printed generated config data is retained/audited from its
            # actual file, never interpreted as an execution request.
            continue
        if not (line.startswith(('/', '$','go tool ','cd ','mkdir ','cp ','rm ','GOROOT=','TERM='))):
            continue
        need(work is not None,'WORK precedes actual reported commands')
        expanded=line.replace('$WORK',work).replace('$GOROOT',CHILD_ENV['GOROOT'])
        args=shlex.split(expanded,posix=True)
        if not args:
            continue
        assignments=[]
        while args and re.fullmatch(r'[A-Z][A-Z0-9_]*=.*',args[0]):
            assignments.append(args.pop(0))
        need(len(assignments)<=8 and all(x.startswith(('GOROOT=','TERM=')) for x in assignments),
             'only known reported tool environment')
        if not args:
            continue
        if args[0]=='cd':
            need(len(args)==2 and not assignments,'one actual displayed directory transition')
            cwd=str(SOURCE) if args[1]=='.' else args[1]
            need(cwd in allowed_cwds and str(PurePosixPath(cwd))==cwd,
                 'displayed tool directory belongs to exact current source model')
            continue
        if args[0] in ('mkdir','cp','rm'):
            # These are Go's printed internal filesystem operations, not an
            # additional shell dispatched by this owner. Actual roots/resources
            # and all proof inputs are checked independently.
            continue
        if args[:3] in (['go','tool','pack'],['go','tool','buildid']):
            need(args[-2:]==['#','internal'],'archive/build-ID action is reported internal')
            for item in args[3:-2]:
                if item.startswith('/'):
                    generated_path(item,work)
            continue
        if args[-2:]==['#','internal']:
            raise RuntimeError('unexpected reported internal tool action')
        commands.append({'argv':args,'environment':assignments,'cwd':cwd})
        need(len(commands)<=2048,'bounded finite reported tool commands')
    need(work is not None and not heredoc,'complete actual -x trace')
    return work,commands

def option(args,name,required=False):
    values=[args[i+1] for i,x in enumerate(args[:-1]) if x==name]
    values += [x[len(name)+1:] for x in args if x.startswith(name+'=')]
    need(len(values)<=1,'unique reported option '+name)
    if required:
        need(len(values)==1,'required reported option '+name)
    return values[0] if values else None

def model_for_sources(package,go_files):
    candidates=[r for r in MODEL['packages'] if not r['generatedTestMain'] and
                package in (r['id'],r['baseImportPath']) and
                sorted(go_files)==sorted(r['goFiles'])]
    need(len(candidates)==1,'reported compilation exactly matches one frozen package variant')
    return candidates[0]

def original_importcfg_emissions(log_raw,work,expected_paths):
    need(type(log_raw) is bytes and len(log_raw)<=LOG_CAP and b'\0' not in log_raw,
         'bounded exact original importcfg trace')
    need(type(work) is str and re.fullmatch(
         re.escape(str(BUILD/'work'))+r'/go-build[0-9]+',work),
         'original importcfg work belongs to the fixed owned build')
    pattern=re.escape(work)+r'/b[0-9]{3}/importcfg(?:\.link)?'
    need(type(expected_paths) is list and 0<len(expected_paths)<=191 and
         all(type(p) is str and re.fullmatch(pattern,p) for p in expected_paths) and
         len(set(expected_paths))==len(expected_paths),
         'closed finite importcfg paths from actual compiler and linker arguments')
    expected=set(expected_paths);emitted={};records=0;body_bytes=0
    variants={r['id'] for r in MODEL['packages']}|{PACKAGE}
    for line in log_raw.decode('utf-8').splitlines():
        now()
        need(len(line.encode())<=1048576,'bounded original importcfg event line')
        if not line.startswith('{"'):
            continue
        obj=parse(line.encode())
        if type(obj) is not dict or 'Action' not in obj:
            continue
        records+=1
        need(records<=20000,'bounded original importcfg event records')
        if obj['Action']!='build-output':
            continue
        output=obj.get('Output')
        need(type(output) is str,'original importcfg build output text')
        cat=re.fullmatch(r"cat >("+pattern+r") << 'EOF' # internal\n([\s\S]*)EOF\n",output)
        echo=re.fullmatch(r"echo '# import config' > \$WORK/(b[0-9]{3}/importcfg) # internal\n",
                          output)
        if cat is None and echo is None:
            continue
        need(set(obj)=={'ImportPath','Action','Output'} and
             type(obj['ImportPath']) is str and obj['ImportPath'] in variants,
             'exact admitted variant of original importcfg emission')
        path=cat.group(1) if cat is not None else work+'/'+echo.group(1)
        body=cat.group(2).encode() if cat is not None else b'# import config\n'
        need(path in expected and path not in emitted,
             'one exact original emission per declared importcfg')
        need(0<len(body)<=2097152 and b'\0' not in body,
             'finite complete original importcfg body')
        body_bytes+=len(body)
        need(body_bytes<=2097152,'bounded complete importcfg emission bodies')
        emitted[path]={'body':body,'bytes':len(body),
            'sha256':hashlib.sha256(body).hexdigest(),'jsonRecord':records,
            'variant':obj['ImportPath'],'kind':'cat' if cat is not None else 'echo'}
    need(set(emitted)==expected,'all declared importcfg bodies emitted exactly once')
    return emitted

def import_config(path,work,proofs,linked=False):
    raw=keep_generated(path,work,proofs)
    emission=IMPORTCFG_EMITTED.get(str(path))
    need(type(emission) is dict and set(emission)=={
         'body','bytes','sha256','jsonRecord','variant','kind'} and
         raw==emission['body'] and len(raw)==emission['bytes'] and
         hashlib.sha256(raw).hexdigest()==emission['sha256'],
         'current whole importcfg equals its exact original trace emission')
    seen={};repeated=[];modules=[];main_seen=False
    for body_line,line in enumerate(raw.decode('utf-8').splitlines(),1):
        now()
        if not line or line.startswith('#'):
            continue
        if line.startswith('packagefile '):
            key,value=line[len('packagefile '):].split('=',1)
            need(base_package(key) in MODEL_PACKAGES,'closed actual imported package')
            if key in seen:
                need(not linked and seen[key]==value,
                     'only identical repeated compiler archive mappings, no conflicts')
                repeated.append({'key':key,'archive':value,'bodyLine':body_line})
            else:
                seen[key]=value
            generated_path(value,work)
            st=metadata(value)
            need(stat.S_ISREG(st[2]) and st[0]==SHM_OWNER[0] and st[3:6]==[0,0,1],
                 'actual generated import archive exists')
        elif line.startswith('importmap '):
            key,value=line[len('importmap '):].split('=',1)
            need(base_package(key) in MODEL_PACKAGES and base_package(value) in MODEL_PACKAGES,
                 'only frozen import remapping')
        elif line.startswith('modinfo '):
            need(linked and not main_seen,'one link module-info record')
            main_seen=True
            quoted=line[len('modinfo '):]
            need(len(quoted)<262144 and quoted.startswith('"') and quoted.endswith('"'),
                 'bounded Go-quoted module info')
            decoded=ast.literal_eval(quoted)
            need(type(decoded) is str,'module info is literal string only')
            known={m['path']:m for m in MODEL['modules']}
            for record in decoded.splitlines():
                if record.startswith('dep\t'):
                    fields=record.split('\t')
                    need(len(fields)==4 and fields[1] in known and
                         fields[2]==known[fields[1]]['version'] and
                         fields[3]==known[fields[1]]['sum'],'exact admitted dependency module')
                    modules.append(fields[1])
                elif record.startswith('mod\t'):
                    fields=record.split('\t')
                    need(len(fields)>=3 and fields[1]=='github.com/anyproto/any-sync-sdk' and
                         fields[2]=='(devel)','current main SDK module')
                elif record.startswith('=>\t'):
                    raise RuntimeError('unexpected module replacement')
        else:
            raise RuntimeError('unknown actual import configuration record')
    if linked:
        need(main_seen and len(modules)==len(set(modules)) and
             set(modules)=={m['path'] for m in MODEL['modules'] if not m['main']},
             'exact twelve non-main modules in generated link metadata')
    return {'path':str(path),'packageFiles':sorted(seen),'modules':sorted(modules),
            'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'identicalRepeatedPackageFiles':repeated,
            'originalEmission':{k:emission[k] for k in
                ('bytes','sha256','jsonRecord','variant','kind')}}

def testmain_proof(path,work,proofs):
    raw=keep_generated(path,work,proofs)
    text=raw.decode('utf-8')
    need(text.startswith("\n// Code generated by 'go test'. DO NOT EDIT.\n") or
         text.startswith("// Code generated by 'go test'. DO NOT EDIT.\n"),
         'genuine Go test-main header')
    names=MODEL['selected']['parents']+MODEL['oldReducerParentsExcluded']
    found=re.findall(r'\{"(Test[A-Za-z0-9_]+)",\s*_test\.([A-Za-z0-9_]+)\}',text)
    need(len(found)==21 and {a for a,b in found}==set(names) and
         all(a==b for a,b in found),'all original21 declarations remain, only6 selected by argv')
    # This is the exact no-TestMain/no-benchmark/no-fuzz/no-example template
    # structure from the captured load/test.go; whitespace is nonsemantic here.
    expected="""package main
import ("os" "testing" "testing/internal/testdeps"
_test "github.com/anyproto/any-sync-sdk/internal/structural")
var tests = []testing.InternalTest{"""+''.join(
        '{"'+a+'",_test.'+b+'},' for a,b in found)+"""}
var benchmarks = []testing.InternalBenchmark{}
var fuzzTargets = []testing.InternalFuzzTarget{}
var examples = []testing.InternalExample{}
func init() {
testdeps.ModulePath = "github.com/anyproto/any-sync-sdk"
testdeps.ImportPath = "github.com/anyproto/any-sync-sdk/internal/structural"
}
func main() {
m := testing.MainStart(testdeps.TestDeps{}, tests, benchmarks, fuzzTargets, examples)
os.Exit(m.Run())
}"""
    stripped=re.sub(r'^//[^\n]*\n','',text.lstrip(),count=1)
    need(re.sub(r'\s+','',stripped)==re.sub(r'\s+','',expected),
         'complete generated testmain template; no added init/TestMain/selection rewrite')
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'declaredParents':21,'selectedParents':6,'oldParentsCompileOnly':15,
            'templateSource':MODEL['basis']['goActionSources']['goLoadTest']}

def vet_config(path,args,work,proofs):
    raw=keep_generated(path,work,proofs)
    cfg=parse(raw)
    need(type(cfg) is dict and cfg.get('Compiler')=='gc' and
         cfg.get('SucceedOnTypecheckFailure') is False and not cfg.get('FixArchive'),
         'actual gc vet config retains typechecking')
    go_files=cfg.get('GoFiles') or []
    candidates=[r for r in MODEL['packages'] if not r['generatedTestMain'] and
                cfg.get('ID') in (r['id'],r['baseImportPath']) and
                sorted(go_files)==sorted(r['goFiles'])]
    need(len(candidates)==1,'vet config matches exact frozen package/source variant')
    model=candidates[0]
    need(cfg['Dir']==model['dir'] and cfg['ImportPath'] in (model['id'],model['baseImportPath']),
         'vet actual physical source directory')
    need(set(cfg.get('NonGoFiles') or [])<=set(model['sFiles']+model['hFiles']),
         'vet active non-Go sources in captured closure')
    need(sorted(cfg.get('IgnoredFiles') or [])==model['ignoredFiles'],
         'exact metadata-derived ignored analyzer inputs, separate from compiled inputs')
    flags=MODEL['standardVetFlags'] if model['standard'] else MODEL['defaultVetFlags']
    need(args[1:-1]==flags,'unchanged actual standard/default vet flags')
    for field in ('PackageFile','PackageVetx'):
        for key,value in (cfg.get(field) or {}).items():
            need(base_package(key) in MODEL_PACKAGES,'closed vet dependency')
            generated_path(value,work)
    for key,value in (cfg.get('ImportMap') or {}).items():
        need(base_package(key) in MODEL_PACKAGES and base_package(value) in MODEL_PACKAGES,
             'closed vet import remap')
    for field in ('VetxOutput','Stdout'):
        generated_path(cfg[field],work,False)
    if model['module'] is not None:
        module=cfg.get('Module')
        need(type(module) is dict and module.get('Path')==model['module']['path'] and
             (module.get('Version') or None)==model['module']['version'] and
             not module.get('Replace') and not module.get('Error'),'vet exact module identity')
    return {'id':model['id'],'standard':model['standard'],'vetxOnly':cfg['VetxOnly'],
            'ignoredAnalyzerInputs':len(model['ignoredFiles']),
            'ignoredAnalyzerInputBytesQualified':False,'defaultFlagsPreserved':True}

def audit_build(log_raw):
    trace,events=parse_events_and_trace(log_raw)
    work,commands=trace_commands(trace)
    need(metadata(work)[0]==SHM_OWNER[0],'actual work remains on qualified tmpfs')
    mkdir_owned(OUTPUT/'build-proof')
    proofs=[];import_paths=set();compiled=set();assembled=set()
    compile_rows=[];vet_rows=[];link_rows=[];binary_runs=[];testmain=None;binary=None
    tools=CHILD_ENV['GOROOT']+'/pkg/tool/linux_arm64/'
    source_paths={r['path'] for r in MODEL['sourceFiles']}
    asm_sources={r['path'] for r in MODEL['sourceFiles'] if 'SFiles' in r['metadataFields']}
    all_go_sources={r['path'] for r in MODEL['sourceFiles'] if 'GoFiles' in r['metadataFields']}
    builtins=[r for r in MODEL['packages'] if r['standard'] and
              r['id'] in ('builtin','unsafe')]
    need(len(builtins)==1 and builtins[0]['id']=='unsafe' and
         not builtins[0]['generatedTestMain'] and
         builtins[0]['dir']==CHILD_ENV['GOROOT']+'/src/unsafe' and
         builtins[0]['goFiles']==[CHILD_ENV['GOROOT']+'/src/unsafe/unsafe.go'] and
         not builtins[0]['sFiles'] and not builtins[0]['cgoFiles'] and
         not builtins[0]['externalToolFiles'],
         'exact admitted standard unsafe metadata-only built-in action')
    builtin_sources=set(builtins[0]['goFiles'])
    need(builtin_sources<=all_go_sources,'built-in source remains in full input admission')
    go_sources=all_go_sources-builtin_sources
    expected_compile_ids={r['id'] for r in MODEL['packages']
                          if not r['generatedTestMain'] and r['id']!='unsafe'}
    need(len(all_go_sources)==1264 and len(go_sources)==1263 and
         len(asm_sources)==60 and len(expected_compile_ids)==189,
         'current exact source model and standard built-in classification')
    for command in commands:
        now()
        args=command['argv'];exe=args[0]
        if exe.startswith(tools):
            name=exe[len(tools):]
            need(name in ('compile','asm','link','vet'),'only four admitted external Go action tools')
            if args[1:]==['-V=full']:
                continue
            if name=='compile':
                need(not any(x.startswith(('-coveragecfg','-race','-msan','-asan','-pgoprofile'))
                             for x in args),'unchanged pure uninstrumented compiler policy')
                package=option(args,'-p',True)
                output=generated_path(option(args,'-o',True),work,False)
                files=[displayed_source_path(x,command['cwd'])
                       for x in args[1:] if x.endswith('.go')]
                if files==[work+'/b001/_testmain.go'] or (
                        len(files)==1 and files[0].endswith('/_testmain.go') and
                        files[0].startswith(work+'/')):
                    need(package=='main' and testmain is None,'one generated testmain compilation')
                    testmain=files[0]
                else:
                    model=model_for_sources(package,files)
                    need(set(files)<=go_sources,'no newly compiled Go source outside exact closure')
                    compiled.update(files)
                    compile_rows.append({'id':model['id'],'sourceCount':len(files),'output':output})
                cfg=option(args,'-importcfg')
                if cfg:
                    import_paths.add((generated_path(cfg,work,False),False))
                need(option(args,'-embedcfg') is None,'no unadmitted embedded-file source expansion')
                sym=option(args,'-symabis')
                if sym:
                    generated_path(sym,work,False)
                hdr=option(args,'-asmhdr')
                if hdr:
                    generated_path(hdr,work,False)
                    raw,_=generated_read(hdr,1048576)
                    need(not re.search(rb'(?m)^\s*#\s*include\b',raw),
                         'generated go_asm.h cannot expand source include graph')
            elif name=='asm':
                files=[displayed_source_path(x,command['cwd'])
                       for x in args[1:] if x.endswith('.s')]
                need(files and set(files)<=asm_sources,'all assembler sources in exact sixty-file closure')
                assembled.update(files)
                output=generated_path(option(args,'-o',True),work,False)
                includes=[args[i+1] for i,x in enumerate(args[:-1]) if x=='-I']
                need(len(includes)==2 and includes[0].rstrip('/')==str(Path(output).parent) and
                     includes[1]==CHILD_ENV['GOROOT']+'/pkg/include',
                     'only owned generated header and captured GOROOT include directory')
                package=option(args,'-p',True)
                candidates=[r for r in MODEL['packages'] if
                            package in (r['id'],r['baseImportPath']) and
                            r['dir']==command['cwd'] and set(files)<=set(r['sFiles'])]
                need(len(candidates)==1,'assembler exact package/directory/source variant')
            elif name=='link':
                need(binary is None,'one actual component link')
                binary=generated_path(option(args,'-o',True),work,False)
                cfg=generated_path(option(args,'-importcfg',True),work,False)
                import_paths.add((cfg,True))
                need(option(args,'-buildmode',True)=='exe' and
                     not any(x.startswith(('-linkmode=external','-linkshared','-race','-msan','-asan'))
                             for x in args),'unchanged ordinary internal pure-Go executable link')
                link_rows.append({'output':binary,'importcfg':cfg})
            else:
                need(args[-1].endswith('/vet.cfg'),'actual vet config argument')
                path=generated_path(args[-1],work,False)
                vet_rows.append(vet_config(path,args,work,proofs))
        elif exe.startswith(work+'/') and exe.endswith('.test'):
            need(len(binary_runs)==0,'one actual selected test invocation')
            required={'-test.run='+MODEL['selected']['runRegexp'],'-test.count=1',
                      '-test.parallel=1','-test.timeout=1m0s','-test.v=test2json'}
            need(required<=set(args[1:]) and '-test.paniconexit0' in args[1:] and
                 not any(x.startswith(('-test.bench','-test.fuzz','-test.list')) for x in args[1:]),
                 'actual generated test keeps original selector/default JSON protocol')
            for value in args[1:]:
                need(value in required or value=='-test.paniconexit0' or
                     value.startswith('-test.testlogfile='+work+'/'),
                     'no extra test command switch')
            binary_runs.append(args)
        else:
            raise RuntimeError('unexpected reported executable '+exe[:512])
    need(compiled==go_sources and assembled==asm_sources and
         len(compiled)==1263 and len(assembled)==60 and
         len(compile_rows)==len(expected_compile_ids) and
         {r['id'] for r in compile_rows}==expected_compile_ids,
         'complete exact active compiled-file set, no missing or expanded source')
    need(testmain is not None and binary is not None and len(binary_runs)==1 and
         binary_runs[0][0]==binary and len(link_rows)==1,
         'same linked/generated/executed test binary')
    need(any(base_package(r['id'])==PACKAGE and not r['vetxOnly'] for r in vet_rows),
         'original target default vet ran successfully')
    main_proof=testmain_proof(testmain,work,proofs)
    import_records=[import_config(path,work,proofs,linked) for path,linked in sorted(import_paths)]
    raw=keep_generated(binary,work,proofs)
    need(len(raw)>=64 and raw[:6]==b'\x7fELF\x02\x01' and
         struct.unpack_from('<H',raw,18)[0]==183,'actual native aarch64 ELF test executable')
    phoff=struct.unpack_from('<Q',raw,32)[0];phsize,phnum=struct.unpack_from('<HH',raw,54)
    need(phsize>=56 and 0<phnum<=128 and phoff+phsize*phnum<=len(raw),'bounded ELF program header table')
    need(all(struct.unpack_from('<I',raw,phoff+i*phsize)[0]!=3 for i in range(phnum)),
         'no external interpreter or inferred Cgo runtime acceptance')
    return {'schema':'pinkha-causal6-actual-build-audit-v1','work':work,
            'reportedToolCommands':len(commands),'compiledPackages':compile_rows,
            'compiledGoFiles':len(compiled),'assembledFiles':len(assembled),
            'metadataGoSourceFiles':len(all_go_sources),
            'builtinMetadataOnly':[{'id':'unsafe','sourceFiles':sorted(builtin_sources),
                                    'stillCoveredByFullInputMetadataAudit':True}],
            'exactCompiledSourceSet':True,'importConfigurations':import_records,
            'generatedTestMain':main_proof,'vet':vet_rows,'defaultVetPreserved':True,
            'ignoredAnalyzerBytesQualified':False,'hermeticResolverOrAnalyzerIOClaim':False,
            'linkedBinary':binary,'actualTestArgv':binary_runs[0],
            'freshCacheOnly':True,'retainedGeneratedProofs':proofs,'testEvents':events}

def parent_mount_check():
    need(B.namespace_ids()==PARENT_NS,'parent namespaces unchanged after child closure')
    rows=B.mountinfo()
    digest=hashlib.sha256(('\n'.join(r['raw'] for r in rows)+'\n').encode()).hexdigest()
    need(digest==PARENT_MOUNT_HASH,'complete parent mount table unchanged')
    need(B.containing_mount(rows,str(BUILD))==SHM_MOUNT,'parent has no leaked child build mount')
    return {'namespacesUnchanged':True,'mountinfoSHA256':digest,'childMountsInParent':False}

def boundary_qualification(request_pin,request,python_pin,actual_argv):
    raw,ready_pin=read_whole(OUTPUT/'boundary-ready.json',65536)
    ready=parse(raw)
    need(ready['schema']=='pinkha-causal6-no-egress-ready-v1' and
         ready['status']=='READY_NO_EGRESS_READONLY_INPUTS_BEFORE_GO_EXEC_NOT_TEST_ACCEPTANCE',
         'actual child boundary READY protocol')
    need(len(LEDGER)==1,'one actual f9 group')
    row=LEDGER[0]
    started_raw,started_pin=read_whole(OUTPUT/'command'/'started.json',1048576)
    result_raw,result_pin=read_whole(OUTPUT/'command'/'result.json',1048576)
    started=parse(started_raw);result=parse(result_raw)
    need(result==row and row['argv']==actual_argv and row['cwd']==str(SOURCE) and
         row['exitCode']==0 and row['processGroupAbsent'] is True and
         row['forcedCleanup'] is False and row['signals']==[] and row['cleanupErrors']==[] and
         row.get('stopReason') is None and not row.get('retentionError') and
         row['unreapedLeaderDuringGroupCleanup'] is True,
         'unchanged f9 normal exit and positive closure; no old PID reprobe')
    need(started['pid']==row['pid'] and started['argv']==actual_argv and started['cwd']==str(SOURCE),
         'actual f9 started/result command correspondence')
    own=ready['owner']
    need(own['pid']==own['pgid']==own['sid']==row['pid'] and
         own['ppid']==os.getpid() and type(own['startTicks']) is int and own['startTicks']>0,
         'same-PID boundary in the actual unreaped-then-closed f9 group')
    need(ready['request']==request_pin and ready['logicalArgv']==LOGICAL_ARGV and
         ready['wrapperSource']=={**request['wrapperSource'],
                                  'metadata':CONTROL_RECORDS[str(PREP/'causal6_boundary.py')]['metadata']},
         'whole request/source/logical command binding')
    need(ready['parentProcess']==request['parentProcess'] and
         ready['beforeNamespaces']==PARENT_NS and
         ready['afterNamespaces']['net']!=PARENT_NS['net'] and
         ready['afterNamespaces']['mnt']!=PARENT_NS['mnt'] and
         all(ready['afterNamespaces'][k]==PARENT_NS[k] for k in PARENT_NS if k not in ('net','mnt')),
         'exact child-only namespace transition')
    need(ready['environmentSHA256']==hashlib.sha256(json.dumps(request['environment'],
         sort_keys=True,separators=(',',':')).encode()).hexdigest(),
         'exact unchanged child environment')
    need(ready['parentMountinfoSHA256']==PARENT_MOUNT_HASH and ready['tmpfsParent']==request['tmpfsParent'],
         'physical shared tmpfs baseline bound to parent request')
    mounts=ready['sourceMounts']
    need(len(mounts)==4 and {r['name'] for r in mounts}==set(request['sourceRoots']),
         'four exact source mounts')
    for r in mounts:
        spec=next(x for x in B.READONLY_ROOTS if x['name']==r['name'])
        m=r['mount']
        need(r['path']==spec['path'] and r['metadata']==request['sourceRoots'][r['name']] and
             r['executable']==spec['executable'] and
             {'ro','nosuid','nodev','noatime'}<=set(m['options']) and
             'rw' not in m['options'] and
             ('noexec' not in m['options'] if spec['executable'] else 'noexec' in m['options']) and
             B.private_mount(m),'actual exact immutable input mount roles')
    bm=ready['buildMount']
    need(bm['mountPoint']==str(BUILD) and bm['fileSystemType']=='tmpfs' and
         bm['majorMinor']==SHM_MOUNT['majorMinor'] and
         bm['root']==B.expected_bind_root(str(BUILD),SHM_MOUNT) and
         {'rw','nosuid','nodev','noatime'}<=set(bm['options']) and
         'noexec' not in bm['options'] and B.private_mount(bm),'actual private executable build mount')
    need(ready['driver']==request['driver'] and
         ready['python']['path']==python_pin['path'] and
         ready['python']['bytes']==python_pin['bytes'] and
         ready['python']['sha256']==python_pin['sha256'] and
         B.without_atime(ready['python']['metadata'])==B.without_atime(python_pin['metadata']),
         'same admitted Go/Python executable identities')
    lib=ready['policyLibrary']
    need(pin3(lib)==pin3(request['library']) and
         B.without_atime(lib['metadata'])==B.without_atime(request['library']['metadata']) and
         B.without_atime(lib['metadataAfterLoad'])==B.without_atime(lib['metadata']),
         'exact policy-library bytes; normal dynamic-load atime separately retained')
    need(ready['syscallRuleCount']==50 and ready['syscallRulesSHA256']==B.RULE_SHA256 and
         ready['namespaceCloneBitsDenied']==B.NAMESPACE_BITS and
         ready['samePIDExecOnly'] is True and ready['execCountAtReceipt']==0 and
         ready['allNamespaceHandlesClosedBeforeGo'] is True,
         'complete no-egress policy and single exec handoff')
    controls=ready['negativeControls']
    expected=['socket-'+x for x in ('ipv4-tcp','ipv4-udp','ipv6-tcp','ipv6-udp','unix',
              'packet','vsock','netlink','raw-ipv4')]+[
              'socketpair-invalid-result-pointer','setns-invalid-fd','unshare-zero',
              'clone3-invalid-arguments','io_uring_setup-invalid-arguments','pidfd_getfd-invalid-arguments']
    need([r['control'] for r in controls]==expected and all(r['passed'] is True for r in controls) and
         [r['errno'] for r in controls]==[1]*12+[38,1,1],
         'all15 actual syscall denial controls')
    status=ready['restrictedStatus']
    need(all(int(status[k],16)==0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')) and
         status['NoNewPrivs']=='1' and status['Seccomp']=='2','irreversible inherited denial')
    before,after=ready['networkBefore'],ready['networkAfter']
    need(before['stableTopology']==after['stableTopology'] and
         before['interfaces']==after['interfaces']==['lo'] and
         before['loopbackFlags'] & 8 and not before['loopbackFlags'] & 1 and
         before['stableTopology']['ipv4']==[] and before['stableTopology']['ipv6Addresses']==[],
         'only down loopback and no usable route')
    std=ready['standardDescriptors']
    need(std['noInheritedNetworkOrNamespaceDescriptors'] is True and
         [r['fd'] for r in std['remaining']]==[0,1,2] and
         std['remaining'][0]['target']=='/dev/null' and
         all(r['target']==str(OUTPUT/'command'/'original.log') for r in std['remaining'][1:]),
         'actual unchanged f9 standard descriptor topology')
    for key in ('capturePrimary','captureTerminal','captureOriginalTool'):
        need(ready[key]==request[key],'current capture pin passed through child')
    return {'ready':ready_pin,'started':started_pin,'result':result_pin,
            'normalGroupClosure':True,'samePIDGoHandoff':True,'negativeControls':15,
            'noSocketExceptions':True,'parentAfter':parent_mount_check(),
            'oldPIDReprobe':False}

def executed_control_audit(pins):
    rows=[]
    for pin in pins:
        raw,current=read_whole(pin['path'],67108864,pin)
        need(B.without_atime(current['metadata'])==B.without_atime(pin['metadata']),
             'executed Python/library all non-atime metadata unchanged')
        rows.append({'before':pin,'after':current,
                     'atimeMayChangeByOrdinaryExecutionOrDlopen':True})
    return rows

def final_retention(result):
    global PHASE,DEADLINE,PRIMARY,TERMINAL
    PHASE='final retention'
    DEADLINE=min(time.monotonic()+30,ABSOLUTE)
    B.DEADLINE=DEADLINE
    resources(stable=True)
    input_metadata_audit('before final retention')
    result['status']='PROVISIONAL_CAUSAL6_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_FINAL_STDOUT'
    result['inputAudits']=list(INPUT_AUDITS)
    result['resourcesBeforeFinal']=LAST_SAMPLE
    result['observedResourcePeaks']=dict(PEAKS)
    result['sampledResources']=list(SAMPLES)
    result['allOwnedGroupsPositivelyAbsent']=all(r.get('processGroupAbsent') is True for r in LEDGER)
    result['commands']=LEDGER
    result['scope']='Six detached causal-window controls only; no CRDT transaction/Object/native/account/cloud/Apple activation credit.'
    PRIMARY=write_new(OUTPUT/'receipt.json',canonical(result),4194304)
    input_metadata_audit('after primary')
    for pin in list(RETAINED):
        raw,current=read_whole(pin['path'],ROOT_CAP,pin)
        need(current==pin,'all retained evidence full readback and metadata')
    resources(stable=True)
    terminal_value={'schema':'pinkha-causal6-terminal-candidate-v1',
        'status':'CANDIDATE_REQUIRES_ORIGINAL_SUCCESSFUL_JOB_AND_FINAL_STDOUT',
        'primary':PRIMARY,'retainedArtifactCountBeforeTerminal':len(RETAINED),
        'allInputsExact':True,'allRetainedArtifactsExact':True,
        'allOwnedGroupsPositivelyAbsent':True,'selectedMethods':6,'selectedChildren':0,
        'resourcesBeforeTerminal':LAST_SAMPLE,'parentMountAfter':parent_mount_check()}
    TERMINAL=write_new(OUTPUT/'terminal-candidate.json',canonical(terminal_value),65536)
    input_metadata_audit('after terminal')
    for pin in (PRIMARY,TERMINAL):
        raw,current=read_whole(pin['path'],4194304,pin)
        need(current==pin,'primary/terminal final whole readback')
    end=resources(stable=True)
    return {'schema':'pinkha-causal6-qualified-controller-stdout-v1',
        'status':'PASS_CAUSAL6_COMPONENT_ONLY_DEFAULT_VET_NO_NATIVE_ACCEPTANCE',
        'primary':PRIMARY,'terminalCandidate':TERMINAL,
        'qualifiedTerminalGate':{'allInputsExact':True,'allRetainedArtifactsExact':True,
            'postAllocationResourcesExact':True,'allOwnedGroupsPositivelyAbsent':True,
            'parentNamespaceMountsUnchanged':True},
        'selectedMethods':6,'selectedChildren':0,'oldReducerEvents':0,
        'resourcesAfterFinalReceipts':end,'futureNativeGrant':False,
        'seconds':time.monotonic()-START}

def failure_retention(error):
    global PHASE,DEADLINE
    failed_phase=PHASE
    PHASE='failure retention'
    DEADLINE=min(time.monotonic()+30,ABSOLUTE)
    if B is not None:
        B.DEADLINE=DEADLINE
    # No failed build-cap guard is re-entered before retaining bounded diagnostics.
    # Root allocation/live floor and memory floor remain mandatory for any write.
    rows=[]
    for r in LEDGER[:1]:
        rows.append({k:r.get(k) for k in ('pid','pgid','exitCode','stopReason',
             'processGroupAbsent','forcedCleanup','signals','cleanupErrors','seconds')})
    observed={'schema':'pinkha-causal6-terminal-failure-v1','status':'FAIL_UNQUALIFIED',
        'failure':(type(error).__name__+': '+str(error))[:2048],
        'phase':failed_phase[:256],'commands':rows,'resourcePeaksObserved':dict(PEAKS),
        'lastResourceSample':LAST_SAMPLE,'completedInputAudits':list(INPUT_AUDITS),
        'observedUnqualifiedTestCounts':dict(OBSERVED_TEST_COUNTS),
        'primary':PRIMARY,'terminalCandidate':TERMINAL,
        'allOwnedGroupsPositivelyAbsent':bool(LEDGER) and all(r.get('processGroupAbsent') is True for r in LEDGER),
        'createdPaths':CREATED[:512],'allObservedTestsUnqualified':True,
        'scope':'Failure evidence only; no method/package/native acceptance.',
        'seconds':time.monotonic()-START}
    saved=None;retention_error=None
    if OUTPUT_CREATED:
        try:
            raw=canonical(observed)
            need(len(raw)<=65536,'bounded failure-only diagnostics')
            saved=write_new(OUTPUT/'terminal-failure.json',raw,65536,failure=True)
        except BaseException as exc:
            retention_error=(type(exc).__name__+': '+str(exc))[:1024]
    return {'schema':'pinkha-causal6-qualified-controller-stdout-v1',
        'status':'FAIL_UNQUALIFIED','phase':failed_phase,
        'failure':observed['failure'],'terminalFailure':saved,'retentionError':retention_error,
        'allOwnedGroupsPositivelyAbsent':observed['allOwnedGroupsPositivelyAbsent'],
        'primary':PRIMARY,'terminalCandidate':TERMINAL,'futureNativeGrant':False}

def main():
    global B,OWNER,PREP_OWNER,PHASE,PARENT_NS,PARENT_MOUNT_HASH,SHM_MOUNT
    global CAPTURE,CAPTURE_STDOUT,MODEL,MODEL_PACKAGES
    need(sys.platform=='linux' and os.uname().machine=='aarch64' and
         os.getuid()==os.geteuid()==0 and sys.flags.isolated==1 and
         sys.dont_write_bytecode,'fixed isolated existing-root aarch64 controller')
    need(len(sys.argv)==9 and sys.argv[1::2]==[
        '--source-bytes','--source-sha256','--source-git-blob','--preparation-inode'] and
        re.fullmatch('[1-9][0-9]{0,7}',sys.argv[2]) and
        re.fullmatch('[0-9a-f]{64}',sys.argv[4]) and
        re.fullmatch('[0-9a-f]{40}',sys.argv[6]) and
        re.fullmatch('[1-9][0-9]{0,19}',sys.argv[8]),
        'closed mandatory exact self source and actual installer-owned preparation inode')
    need(os.path.abspath(__file__)==str(SELF),'fixed installed controller path')
    os.umask(0o077)
    # Soft parent limits remain256MiB/64FD. The unchanged f9 child inherits
    # hard4GiB/256FD so its post-capability-drop soft-limit change can succeed.
    resource.setrlimit(resource.RLIMIT_AS,(PARENT_AS,CHILD_AS))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,256))
    resource.setrlimit(resource.RLIMIT_FSIZE,(134217728,134217728))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGALRM):
        signal.signal(sig,interrupted)
    signal.setitimer(signal.ITIMER_REAL,max(.001,ABSOLUTE-time.monotonic()))
    PREP_OWNER=[2049,int(sys.argv[8]),16832,0,0]
    need(owner5(PREP)==PREP_OWNER and owner5('/var/lib')==[2049,83657,16877,0,0],
         'actual exclusive installed source owner and fixed physical parent')
    need(absent(OUTPUT) and absent(BUILD),'fresh output/build never reused')
    pin={'bytes':int(sys.argv[2]),'sha256':sys.argv[4],'gitBlob':sys.argv[6]}
    control(SELF.name,pin)
    raw=control('causal6_boundary.py',CONTROL_PINS['causal6_boundary.py'])
    B=types.ModuleType('causal6_boundary_source')
    B.__file__=str(PREP/'causal6_boundary.py')
    exec(compile(raw,B.__file__,'exec'),B.__dict__)
    B.DEADLINE=DEADLINE
    OWNER=types.ModuleType('causal6_unchanged_f9')
    OWNER.__file__=str(PREP/'owned_commands.py')
    exec(compile(control('owned_commands.py',CONTROL_PINS['owned_commands.py']),
                 OWNER.__file__,'exec'),OWNER.__dict__)
    need(OWNER.STOP_SIGNALS=={signal.SIGTERM,signal.SIGINT},'unchanged f9 signal policy')
    packet=parse(control('capture-packet.json',CONTROL_PINS['capture-packet.json']))
    closure=parse(control('source-closure.json',CONTROL_PINS['source-closure.json']))
    MODEL=parse(control('compiler-model.json',CONTROL_PINS['compiler-model.json']))
    need(MODEL['selected']==closure['selected'] and MODEL['sourceFiles']==closure['files'] and
         MODEL['modules']==closure['modules'] and
         len(MODEL['packages'])==191 and len(MODEL['sourceFiles'])==1330 and
         len(MODEL['modules'])==13 and
         all(not r['cgoFiles'] and not r['externalToolFiles'] for r in MODEL['packages']),
         'exact admitted pure-Go closure/model, CGO policy not switched')
    need({r['id']:r['metadataSHA256'] for r in MODEL['packages']}==
         {r['importPath']:r['canonicalDescriptionSHA256'] for r in closure['packages']},
         'all191 exact actual metadata identities')
    MODEL_PACKAGES={r['baseImportPath'] for r in MODEL['packages']}
    CAPTURE,CAPTURE_STDOUT=capture_admission(packet)
    need(CAPTURE['closure']==CONTROL_PINS['source-closure.json'] and
         CAPTURE['sourceMap']==packet['sourceMap'],'current827 source composition joins')
    names=[];fd=physical(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        with os.scandir(fd) as entries:
            for entry in entries:
                now();need(len(names)<7,'closed seven-file preparation directory')
                names.append(entry.name)
        need(set(names)==set(CONTROL_PINS)|{SELF.name},'exact installed control membership')
    finally:
        os.close(fd)
    PARENT_NS=B.namespace_ids()
    rows=B.mountinfo()
    PARENT_MOUNT_HASH=hashlib.sha256(('\n'.join(r['raw'] for r in rows)+'\n').encode()).hexdigest()
    SHM_MOUNT=B.containing_mount(rows,str(BUILD))
    need(SHM_MOUNT['raw']==SHM_MOUNT_RAW and owner5('/dev/shm')==SHM_OWNER and
         'noexec' not in SHM_MOUNT['options'],'observed executable tmpfs mount identity')
    PHASE='initial resource and source admission'
    initial=resources(initial=True)
    input_metadata_audit('before any runtime effect')
    python_path=os.readlink('/proc/self/exe')
    python_meta=metadata(python_path)
    need(stat.S_ISREG(python_meta[2]) and 0<python_meta[6]<=67108864,'bounded current Python executable')
    python_raw,python_pin=read_whole(python_path,67108864)
    need(python_raw[:4]==b'\x7fELF','current Python is an actual ELF tool')
    del python_raw
    library_meta=metadata(B.LIBRARY)
    library_raw,library_pin=read_whole(B.LIBRARY,8388608,
        {'bytes':library_meta[6],'sha256':B.LIBRARY_SHA256})
    need(library_raw[:4]==b'\x7fELF','pinned actual seccomp ELF library')
    del library_raw
    go=next(r for r in CAPTURE['inputs'] if r['path']==LOGICAL_ARGV[0])
    driver={'path':go['path'],'bytes':go['bytes'],'sha256':go['sha256'],'metadata':go['identity']}
    resources(initial=True)
    PHASE='exclusive runtime preparation'
    for path in (OUTPUT,BUILD,BUILD/'cache',BUILD/'work',BUILD/'home',
                 BUILD/'home'/'cache',BUILD/'home'/'config',BUILD/'gopath'):
        mkdir_owned(path)
    for path in (BUILD/'cache',BUILD/'work',BUILD/'gopath'):
        fd=physical(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            with os.scandir(fd) as it:
                need(next(it,None) is None,'fresh empty private generated-input directory')
        finally:
            os.close(fd)
    env=dict(CHILD_ENV)
    if 'HOME' in os.environ:
        env['HOME']=os.environ['HOME']  # Keep the caller value; never repurpose HOME.
    request={'schema':'pinkha-causal6-no-egress-request-v1',
        'wrapperSource':pin3(CONTROL_RECORDS[str(PREP/'causal6_boundary.py')]),
        'logicalArgv':LOGICAL_ARGV,'environment':env,'parentNamespaces':PARENT_NS,
        'parentProcess':current_parent(),
        'sourceRoots':{**{k:v['identity'] for k,v in CAPTURE['roots'].items()},
                       'controls':metadata(PREP)},
        'ownedDirectories':dict(DIRECTORIES),'driver':driver,'python':python_pin,'library':library_pin,
        'capturePrimary':CAPTURE_PRIMARY,'captureTerminal':CAPTURE_TERMINAL,
        'captureOriginalTool':pin3(CONTROL_RECORDS[str(PREP/'capture-original-tool.json')]),
        'tmpfsParent':{'path':'/dev/shm','owner':SHM_OWNER,'mount':SHM_MOUNT},
        'parentMountinfoSHA256':PARENT_MOUNT_HASH}
    request_pin=write_new(OUTPUT/'request.json',canonical(request),65536)
    actual_argv=[python_path,'-I','-B','-c',BOOTSTRAP,str(PREP/'causal6_boundary.py'),
        str(CONTROL_PINS['causal6_boundary.py']['bytes']),
        CONTROL_PINS['causal6_boundary.py']['sha256'],str(OUTPUT/'request.json'),
        str(request_pin['bytes']),request_pin['sha256']]
    PHASE='sole f9 Go build/default vet/six tests'
    log_path,row=OWNER.run(OUTPUT/'command',actual_argv,SOURCE,env,540,observe,save,digest,LEDGER)
    PHASE='post-closure actual build and input qualification'
    parent_mount_check()
    boundary=boundary_qualification(request_pin,request,python_pin,actual_argv)
    raw,log_pin=read_whole(log_path,LOG_CAP)
    need(row['logSHA256']==log_pin['sha256'],'original f9 log whole hash')
    RETAINED.extend([log_pin,boundary['ready']])
    build=audit_build(raw)
    input_metadata_audit('after normal Go group closure')
    executed=executed_control_audit([python_pin,library_pin])
    resources(stable=True)
    result={'schema':'pinkha-causal6-component-receipt-v1',
        'controllerSource':CONTROL_RECORDS[str(SELF)],
        'sourceControls':dict(CONTROL_RECORDS),'sourceCapture':{
            'primary':CAPTURE_PRIMARY,'terminal':CAPTURE_TERMINAL,
            'originalTool':pin3(CONTROL_RECORDS[str(PREP/'capture-original-tool.json')]),
            'qualifiedOutcome':CAPTURE_STDOUT['status'],
            'deltaAdmission':CAPTURE['deltaAdmission'],'nativeAcceptance':False},
        'initialResources':initial,'boundary':boundary,'actualBuild':build,
        'originalLog':log_pin,'logicalArgv':LOGICAL_ARGV,'environment':env,
        'executedControlTools':executed,
        'policy':{'newDetachedComponent':True,'freshCacheOnly':True,'defaultVet':True,
                  'CGO_ENABLED':'1','CgoGraph':False,'ROOTCap':ROOT_CAP,'tmpfsCap':SHM_CAP,
                  'allOriginalThresholdsPreserved':True,'fitClaim':False}}
    return final_retention(result)

BOOTSTRAP = "import os,sys,stat,hashlib\np=sys.argv[1];n=int(sys.argv[2]);h=sys.argv[3]\nassert sys.flags.isolated==1 and sys.dont_write_bytecode and 0<n<=131072\nassert p=='/var/lib/pinkha-w1-causal6-component-20261129-shm-preparation2/causal6_boundary.py'\ndef ident(s):\n return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]\nd=os.open('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)\ntry:\n for part in p.split('/')[1:-1]:\n  q=os.open(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d);os.close(d);d=q\n f=os.open(p.rsplit('/',1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=d)\n try:\n  m=ident(os.fstat(f));assert m[2:7]==[33152,0,0,1,n]\n  a=[];total=0\n  while True:\n   b=os.read(f,min(65536,n+1-total))\n   if not b: break\n   total+=len(b);assert total<=n;a.append(b)\n  raw=b''.join(a)\n  assert len(raw)==n and hashlib.sha256(raw).hexdigest()==h and ident(os.fstat(f))==m\n  assert ident(os.stat(p.rsplit('/',1)[1],dir_fd=d,follow_symlinks=False))==m\n finally: os.close(f)\nfinally: os.close(d)\nsys.argv=[p,*sys.argv[4:]]\nexec(compile(raw,p,'exec'),{'__name__':'__main__','__file__':p})\n"

if __name__=='__main__':
    exit_code=1
    try:
        final=main()
        raw=canonical(final)
        need(len(raw)<=16384,'bounded qualified final stdout')
        now()
        sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
        now()
        exit_code=0
    except BaseException as error:
        try:
            final=failure_retention(error)
            raw=canonical(final)
            need(len(raw)<=16384,'bounded original failure stdout')
            sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
        except BaseException:
            pass
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        if B is not None:
            B.close_sockets()
            B.close_fds()
    raise SystemExit(exit_code)
