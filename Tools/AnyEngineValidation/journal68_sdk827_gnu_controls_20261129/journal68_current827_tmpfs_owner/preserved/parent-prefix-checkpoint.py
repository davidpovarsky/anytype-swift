#!/usr/bin/env python3
"""One exact current SDK827 journal cohort with physical DB fixtures and RAM build.

This is an explicit source reconstruction from whole retained ownership controls.
No equivalence to a lost abbreviated parent/entry is asserted. One original f9
Go command, default vet, CGO1, paired immutable cache/input proof and exact68
events remain mandatory. Source-only until separately admitted by Root.
"""
import base64
import copy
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

OUTPUT=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-attempt1")
PREP=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1")
BUILD=Path("/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1")
SOURCE=Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate")
EVIDENCE_PARENT=Path("/mnt/development/projects/evidence")
EVIDENCE_PARENT_OWNER=[2064,28196,17917,1001,1002]
SELF=PREP/'qualify_journal68.py'
FIXTURES=OUTPUT/'fixtures'
CONTROL_PINS=json.loads("{\"journal_boundary.py\":{\"gitBlob\":\"23a6364d695e4c302086e0298becfa56cdda17ba\",\"bytes\":60715,\"sha256\":\"f29c09cb6661857a2a359298cb9f65ee1d9835cd3d1a852d50fe677cad47053e\"},\"journal_test_exec.py\":{\"gitBlob\":\"ff798ad28d986d2e5b5c1b98727b6d5215c9e8df\",\"bytes\":19197,\"sha256\":\"357532d7c29a6a82a36a949b310143eb31673eac1d3f6a72554fedfca46e8a35\"},\"journal_prerequisites.py\":{\"gitBlob\":\"e25ee7a720916a5c6cc17dc53f0895f74380fefb\",\"bytes\":39718,\"sha256\":\"1aec4733240dd7d7f2e92f721c82d7eb7cfa04b19e73e67c1ecb366d592ecc0b\"},\"gnu5_qualified_observation.py\":{\"gitBlob\":\"668dd3c9423042b995710378c418afc0d50c9395\",\"bytes\":54139,\"sha256\":\"4583aec5479a51d5f5409931b7f1d0fe3856786af99d2aade1d109a623ceffee\"},\"gnu_inputs.py\":{\"gitBlob\":\"4af4a30eb1f1c915362c42ec07ebd9976f2f43d5\",\"bytes\":90030,\"sha256\":\"49d224d2dad61d603648dc200d7e1e1ed123920e1e7ffbc88455a05750f00a05\"},\"journal_build_audit.py\":{\"gitBlob\":\"13d4047704e06dce83c85158606e029f2930969e\",\"bytes\":37629,\"sha256\":\"339a52159078eabe2cd26956705cb7bc416f9c95ecea62e3c3406ef55741d948\"},\"runtime-model.json\":{\"gitBlob\":\"2378088d8c96d9d38482a8d6be255c5a6316ff5e\",\"bytes\":1392463,\"sha256\":\"8909621adfe2a8af8db074166a79184dd17284594bd913d3e15eaac7cc3e207e\"},\"owned_commands.py\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"capture-packet.json\":{\"bytes\":927162,\"sha256\":\"8569554a1907090332a613bc132d6bdb5c2c689f27bd8148a8e2f7b8ed10e641\",\"gitBlob\":\"dd7cd0aa89ecf56719802f9b9244e66e80e5279b\"},\"selection.json\":{\"bytes\":9788,\"sha256\":\"dea71d0a02419c607ea6af32885d5bdf079d6c2625f2bc16b5283a3b17388fa1\",\"gitBlob\":\"438b623ce14caf4f5803a4fd0dc92903fbe70c75\"},\"cache-origin-original-job.json\":{\"bytes\":1031,\"sha256\":\"e4170ebc7567a4d53ea3ba7ec00e5a2817dcb7dad6411be506e809f7dae5edcf\",\"gitBlob\":\"abfbcb566bc764de950249304e33004bf645df62\"},\"cache-origin-qualification.json\":{\"bytes\":9397,\"sha256\":\"7b65ca5b8d011c920f7b8c0a8c14b2fedac0e04dbfef67d70ad9e5875bb64acb\",\"gitBlob\":\"75d8b8367a56a38ad852c597298b825542a0235b\"}}")
CHILD_ENV=json.loads("{\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CGO_ENABLED\":\"1\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"GOARCH\":\"arm64\",\"GOCACHE\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/cache-view\",\"GOENV\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"256MiB\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"GOOS\":\"linux\",\"GOPROXY\":\"off\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOSUMDB\":\"off\",\"GOTMPDIR\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/temporary\",\"GOTOOLCHAIN\":\"local\",\"GOWORK\":\"off\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"PYTHONDONTWRITEBYTECODE\":\"1\",\"TMPDIR\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/compiler-tmp\",\"TZ\":\"UTC\",\"XDG_CACHE_HOME\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/xdg-cache\",\"XDG_CONFIG_HOME\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/xdg-config\",\"GOPATH\":\"/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1/gopath\"}")
PACKAGE="github.com/anyproto/any-sync-sdk/internal/migrationintent"
RUN_PATTERN="^(TestStructuralEditorGroupJournalFirstEnvelopeAndColdRead|TestStructuralEditorGroupJournalDurabilityFailureKeepsFirst|TestStructuralEditorGroupJournalImmutableCollisions|TestStructuralEditorGroupJournalOwnTransactionAndCancellation|TestStructuralEditorGroupJournalBindingAndValueRefusals|TestStructuralEditorGroupJournalCanonicalStoredBody|TestStructuralEditorGroupJournalInclusiveLimits|TestStructuralEditorGroupJournalOperationNamespaceAndForeignStore)$"
LOCAL_DYNAMIC={'runtime-inputs.json','capture-original-tool.json','capture-qualification.json','gnu-original-job.json'}
ROOT_LIVE=1073741824
DEV_LIVE,DEV_INITIAL=536870912,654311424
SOURCE_CAP,FIXTURE_CAP,EVIDENCE_CAP=33554432,67108864,16777216
SHM_CAP,SHM_INITIAL,SHM_LIVE=268435456,402653184,134217728
MEM_INITIAL,MEM_LIVE=1409286144,402653184
GROUP_RSS_CAP,PARENT_RSS_CAP,COMBINED_CAP=536870912,134217728,1006632960
ACCOUNTING_ALLOWANCE=67108864
PARENT_AS,CHILD_AS,FINAL_RESERVE=268435456,4294967296,1048576
LOG_CAP,ENTRY_CAP,ONE_FILE_CAP=8388608,20000,67108864
SHM_OWNER=[31,1,17407,0,0]
SHM_MOUNT_RAW='37 30 0:31 / /dev/shm rw,nosuid,nodev shared:4 - tmpfs tmpfs rw,inode64'
START=time.monotonic()
DEADLINE=START+600
ABSOLUTE=START+660
B=OWNER=PR=PR_MODULE=AUDIT=None
PHASE='before admission'
PREP_OWNER=None
CREATED=[]
DIRECTORIES={}
CONTROL_RECORDS={}
INPUT_AUDITS=[]
LEDGER=[]
RETAINED=[]
ARTIFACTS={}
SAMPLES=[]
PEAKS={'sourceChargedBytes':0,'fixtureChargedBytes':0,'evidenceChargedBytes':0,
       'tmpfsChargedBytes':0,'groupRSSBytes':0,'parentRSSBytes':0,'combinedBytes':0}
PARENT_NS=PARENT_MOUNT_HASH=SHM_MOUNT=None
MODEL=None
LAST_SAMPLE=None
LAST_CHECKPOINT_SAMPLE=0.0
OUTPUT_CREATED=BUILD_CREATED=False
PRIMARY=TERMINAL=None
LOGICAL_ARGV=None
WORK_ROOT=None
BEFORE_PAIR=False
PAIR_FINAL_ATTEMPTED=False
CALLER_FAILED=False

def need(value, message):
    if not value:
        raise RuntimeError(message)

def now():
    need(time.monotonic() < DEADLINE and time.monotonic() < ABSOLUTE,
         'journal68 phase/absolute deadline')

def interrupted(number, _frame):
    raise RuntimeError('journal68 controller interrupted by '+str(number))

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
        need(time.monotonic()-began<5,'bounded owned allocation census')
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
            kernel_work=path==str(BUILD/'cache-work'/'work')
            wanted_mode=0 if kernel_work else 0o700
            need(before[0]==device and stat.S_ISDIR(before[2]) and before[3:5]==[0,0]
                 and stat.S_IMODE(before[2])==wanted_mode,
                 'private owned directory or exact kernel-created work descendant')
            if kernel_work:
                need(device==31 and owner5(BUILD/'cache-work')==DIRECTORIES[str(BUILD/'cache-work')],
                     'mode0000 exception only beneath this owned overlay work root')
            count+=1;dirs+=1
            need(count<=maximum,'owned entry cap before discovery')
            charged+=max(before[6],before[7]*512);logical+=before[6]
            with os.scandir(fd) as entries:
                for item in entries:
                    now()
                    need(count+len(pending)<maximum,'owned entry cap during discovery')
                    need(item.name not in ('.','..') and '/' not in item.name,'ordinary owned child')
                    try:
                        st=os.stat(item.name,dir_fd=fd,follow_symlinks=False)
                    except FileNotFoundError:
                        need(not stable,'final owned file disappeared')
                        continue
                    need(st.st_dev==device and st.st_uid==st.st_gid==0,'same owned device and uid/gid')
                    child=path+'/'+item.name
                    if stat.S_ISDIR(st.st_mode):
                        pending.append(child)
                    else:
                        need(stat.S_ISREG(st.st_mode) and st.st_nlink==1
                             and 0<=st.st_size<=ONE_FILE_CAP and not(st.st_mode&0o7022),
                             'bounded ordinary owned file, no special/link/whiteout/setid')
                        count+=1;files+=1
                        need(count<=maximum,'owned entry cap')
                        charged+=max(st.st_size,st.st_blocks*512);logical+=st.st_size
            if stable:
                need(identity(os.fstat(fd))==before and metadata(path)==before,
                     'final owned directory full11 stable during census')
        finally:
            os.close(fd)
    return {'entries':count,'files':files,'directories':dirs,
            'chargedBytes':charged,'logicalBytes':logical}

def physical_charge(stable=False):
    sources=census(PREP,ENTRY_CAP,PREP_OWNER,stable)
    output=census(OUTPUT,ENTRY_CAP,DIRECTORIES.get(str(OUTPUT)),stable)
    fixtures=census(FIXTURES,ENTRY_CAP,DIRECTORIES.get(str(FIXTURES)),stable)
    need(output['chargedBytes']>=fixtures['chargedBytes'],'fixture subset of physical output')
    return {'source':sources,'output':output,'fixture':fixtures,
            'evidenceChargedBytes':output['chargedBytes']-fixtures['chargedBytes']}

def resources(initial=False,stable=False,retain=True):
    now()
    root=os.statvfs('/')
    dev=os.statvfs('/mnt/development')
    shm=os.statvfs('/dev/shm')
    need(owner5(EVIDENCE_PARENT)==EVIDENCE_PARENT_OWNER and owner5('/dev/shm')==SHM_OWNER,
         'unchanged physicalDEV and shared tmpfs parent identities')
    mounts=B.mountinfo()
    need(B.containing_mount(mounts,str(BUILD))==SHM_MOUNT,
         'unchanged parent tmpfs mount; no shared remount')
    charge=physical_charge(stable)
    tmp=census(BUILD,ENTRY_CAP,DIRECTORIES.get(str(BUILD)),stable)
    group,members=group_rss()
    parent=rss(os.getpid())
    mem=memory_available()
    combined=tmp['chargedBytes']+group+parent+ACCOUNTING_ALLOWANCE
    entry_count=charge['source']['entries']+charge['output']['entries']+tmp['entries']
    current={'rootFreeBytes':root.f_bavail*root.f_frsize,
       'developmentFreeBytes':dev.f_bavail*dev.f_frsize,
       'tmpfsAvailableBytes':shm.f_bavail*shm.f_frsize,'tmpfsAvailableInodes':shm.f_favail,
       'MemAvailableBytes':mem,'sourceChargedBytes':charge['source']['chargedBytes'],
       'fixtureChargedBytes':charge['fixture']['chargedBytes'],
       'evidenceChargedBytes':charge['evidenceChargedBytes'],
       'tmpfsChargedBytes':tmp['chargedBytes'],'ownedEntries':entry_count,
       'groupRSSBytes':group,'groupMembers':members,'parentRSSBytes':parent,
       'accountingAllowanceBytes':ACCOUNTING_ALLOWANCE,'combinedBytes':combined,
       'seconds':time.monotonic()-START}
    for key in PEAKS:PEAKS[key]=max(PEAKS[key],current[key])
    if retain and (not SAMPLES or current['seconds']-SAMPLES[-1]['seconds']>=5):
        need(len(SAMPLES)<140,'bounded resource samples')
        SAMPLES.append(current)
    global LAST_SAMPLE
    LAST_SAMPLE=current
    reserve=0 if PHASE in ('final retention','failure retention') else FINAL_RESERVE
    need(current['rootFreeBytes']>=ROOT_LIVE,'unchanged ROOT live floor')
    need(current['developmentFreeBytes']>=(DEV_INITIAL if initial else DEV_LIVE),
         'distinct proposed physicalDEV admission/live gate')
    need(current['sourceChargedBytes']<=SOURCE_CAP and current['fixtureChargedBytes']<=FIXTURE_CAP
         and current['evidenceChargedBytes']<=EVIDENCE_CAP-reserve,
         'separate physical source, real-DB fixture and evidence categories')
    need(current['tmpfsAvailableBytes']>=(SHM_INITIAL if initial else SHM_LIVE)
         and shm.f_favail>=(24096 if initial else 4096),
         'unchanged alternative tmpfs free/inode gates')
    need(tmp['chargedBytes']<=SHM_CAP and entry_count<=ENTRY_CAP,'combined owned RAM/entry caps')
    need(mem>=(MEM_INITIAL if initial else MEM_LIVE),'unchanged alternative memory free gate')
    need(group<=GROUP_RSS_CAP and parent<=PARENT_RSS_CAP and combined<=COMBINED_CAP,
         'original independent sampled RSS and conservative combined charge caps')
    path=OUTPUT/'command'/'original.log'
    if not absent(path):need(metadata(path)[6]<=LOG_CAP,'whole original8MiB log cap')
    return current

def checkpoint():
    global LAST_CHECKPOINT_SAMPLE
    now()
    if B is not None and SHM_MOUNT is not None and time.monotonic()-LAST_CHECKPOINT_SAMPLE>=.2:
        LAST_CHECKPOINT_SAMPLE=time.monotonic()
        resources(retain=True)
    return None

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
    need(path in (OUTPUT,BUILD) or str(path).startswith(str(BUILD)+'/')
         or str(path).startswith(str(OUTPUT)+'/'),'closed owned creation')
    need(absent(path),'exclusive new owned directory')
    resources()
    ram=path==BUILD or str(path).startswith(str(BUILD)+'/')
    if ram:
        v=os.statvfs('/dev/shm')
        need(v.f_bavail*v.f_frsize>=SHM_LIVE+65536
             and census(BUILD,ENTRY_CAP,DIRECTORIES.get(str(BUILD)))['chargedBytes']+65536<=SHM_CAP,
             'reserve RAM directory before effect')
    else:
        v=os.statvfs('/mnt/development')
        charge=physical_charge()
        need(v.f_bavail*v.f_frsize>=DEV_LIVE+65536+FINAL_RESERVE
             and charge['evidenceChargedBytes']+65536+FINAL_RESERVE<=EVIDENCE_CAP,
             'reserve physical directory and final evidence before effect')
    parent=physical(path.parent,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        os.mkdir(path.name,0o700,dir_fd=parent)
        CREATED.append(str(path))
        fd=physical(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
        try:
            os.fchown(fd,0,0);os.fchmod(fd,0o700);os.fsync(fd)
            row=identity(os.fstat(fd))
            need(row[0]==(31 if ram else 2064) and row[3:5]==[0,0]
                 and stat.S_IMODE(row[2])==0o700,'actual private role filesystem/owner')
            DIRECTORIES[str(path)]=row[:5]
        finally:os.close(fd)
        os.fsync(parent)
    finally:os.close(parent)
    if path==OUTPUT:OUTPUT_CREATED=True
    if path==BUILD:BUILD_CREATED=True

def write_new(path,raw,maximum=4194304,failure=False):
    now()
    path=Path(path)
    need(str(path).startswith(str(OUTPUT)+'/') and not str(path).startswith(str(FIXTURES)+'/')
         and type(raw) is bytes and len(raw)<=maximum,'bounded owned evidence only')
    need(absent(path),'never overwrite original or retained evidence')
    allocation=((len(raw)+4095)//4096)*4096
    reserve=0 if PHASE in ('final retention','failure retention') else FINAL_RESERVE
    charge=physical_charge()
    v=os.statvfs('/mnt/development')
    need(charge['evidenceChargedBytes']+allocation+65536+reserve<=EVIDENCE_CAP
         and v.f_bavail*v.f_frsize>=DEV_LIVE+allocation+65536+reserve
         and os.statvfs('/').f_bavail*os.statvfs('/').f_frsize>=ROOT_LIVE,
         'prospective physical evidence allocation and both unchanged live floors')
    if not failure:resources()
    else:need(memory_available()>=MEM_LIVE,'failure retention memory floor')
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
            v=os.statvfs('/mnt/development')
            need(v.f_bavail*v.f_frsize>=DEV_LIVE+remaining+65536+reserve,
                 'remaining encoded bytes and floor before each write')
            count=os.write(fd,raw[offset:offset+65536])
            need(count>0,'positive evidence write');offset+=count
        os.fsync(fd)
        os.close(fd);fd=None
        os.fsync(parent)
    finally:
        if fd is not None:os.close(fd)
        os.close(parent)
    actual,pin=read_whole(path,maximum)
    need(actual==raw and pin['metadata'][2:6]==[33152,0,0,1],'durable full evidence readback')
    need(physical_charge()['evidenceChargedBytes']<=EVIDENCE_CAP
         and os.statvfs('/mnt/development').f_bavail*os.statvfs('/mnt/development').f_frsize>=DEV_LIVE,
         'actual physical evidence cap and floor after allocation')
    if not failure:resources()
    RETAINED.append(pin)
    return pin

def save(path,value):
    return write_new(path,canonical(value),1048576)

def digest(path):
    return read_whole(path,LOG_CAP)[1]['sha256']

