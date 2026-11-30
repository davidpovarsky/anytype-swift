#!/usr/bin/env python3
"""One exact current SDK838 journal cohort with physical DB fixtures and RAM build.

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

OUTPUT=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-attempt1")
PREP=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1")
BUILD=Path("/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1")
SOURCE=Path("/var/lib/pinkha-w1-structural-sdk838-20261129-metadata1/candidate")
SDK_OWNER=[2049,2911391,16832,0,0]
EVIDENCE_PARENT=Path("/mnt/development/projects/evidence")
EVIDENCE_PARENT_OWNER=[2064,28196,17917,1001,1002]
SELF=PREP/'qualify_journal68.py'
FIXTURES=OUTPUT/'fixtures'
CONTROL_PINS=json.loads("{\"journal_boundary.py\":{\"gitBlob\":\"3a646825a6687a17b7f7af60dcfbedfbebd03633\",\"bytes\":60715,\"sha256\":\"809d2ee4eb12c051fe0bc28ed3b6f722aeb2728e4197ef21f7403b55465694dd\"},\"journal_test_exec.py\":{\"gitBlob\":\"c53d5e35df710d6c87a28ec18635431977d41caf\",\"bytes\":22177,\"sha256\":\"f2f8d5d627e36855bce2c35885063ec633c9d46b2d9218aab29bf2a1b442d5ad\"},\"journal_prerequisites.py\":{\"gitBlob\":\"652116b7cbc9e8fda72ee962e879a2de4b4a279b\",\"bytes\":68920,\"sha256\":\"9cc2530133850e7ef04e1101cae01892d9adf214a9895a7d2765ee27d4088bcc\"},\"gnu8_qualified_observation.py\":{\"gitBlob\":\"5dd382c5e3fe755847babc5703f64d70ed2c068a\",\"bytes\":82285,\"sha256\":\"89116a0e236e5613b2769b263bfc1e6134d4d3fddeee755ea14bd87c008fd816\"},\"gnu_inputs.py\":{\"gitBlob\":\"4af4a30eb1f1c915362c42ec07ebd9976f2f43d5\",\"bytes\":90030,\"sha256\":\"49d224d2dad61d603648dc200d7e1e1ed123920e1e7ffbc88455a05750f00a05\"},\"journal_build_audit.py\":{\"gitBlob\":\"7f5dbed0d25329c0c429eadce1a91c2ff396c230\",\"bytes\":54459,\"sha256\":\"2e196d8f64b1864e20f1c1edbabecf4e063321a920eeadbbee15b1bd7b250854\"},\"runtime-model.json\":{\"gitBlob\":\"53f2ffd182c30743121f781ba2b52464a81cfe63\",\"bytes\":1394120,\"sha256\":\"a25f97a992bed7ff9e4923eeff2ff28e1c914bbfba99a8cc0f8c32c35f15ecf7\"},\"owned_commands.py\":{\"gitBlob\":\"e2155f395e5839ba0f8ed41e1057b9a228415f2c\",\"bytes\":9527,\"sha256\":\"f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56\"},\"capture-packet.json\":{\"gitBlob\":\"6665c7fce614671d727cdb73f9b5372387a89740\",\"bytes\":926704,\"sha256\":\"aac8abedf8a85b6cfb6b3294a4864a67beaff8dd9bac3e483bcd276a5a0178a8\"},\"selection.json\":{\"bytes\":9788,\"sha256\":\"dea71d0a02419c607ea6af32885d5bdf079d6c2625f2bc16b5283a3b17388fa1\",\"gitBlob\":\"438b623ce14caf4f5803a4fd0dc92903fbe70c75\"},\"cache-origin-original-job.json\":{\"bytes\":1031,\"sha256\":\"e4170ebc7567a4d53ea3ba7ec00e5a2817dcb7dad6411be506e809f7dae5edcf\",\"gitBlob\":\"abfbcb566bc764de950249304e33004bf645df62\"},\"cache-origin-qualification.json\":{\"bytes\":9397,\"sha256\":\"7b65ca5b8d011c920f7b8c0a8c14b2fedac0e04dbfef67d70ad9e5875bb64acb\",\"gitBlob\":\"75d8b8367a56a38ad852c597298b825542a0235b\"}}")
CHILD_ENV=json.loads("{\"CC\":\"/usr/bin/aarch64-linux-gnu-gcc-13\",\"CGO_ENABLED\":\"1\",\"CXX\":\"/usr/bin/aarch64-linux-gnu-g++-13\",\"GOARCH\":\"arm64\",\"GOCACHE\":\"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/cache-view\",\"GOENV\":\"off\",\"GOFLAGS\":\"-mod=readonly\",\"GOMAXPROCS\":\"2\",\"GOMEMLIMIT\":\"256MiB\",\"GOMODCACHE\":\"/root/go/pkg/mod\",\"GOOS\":\"linux\",\"GOPROXY\":\"off\",\"GOROOT\":\"/mnt/development/toolchains/go1.27.4/go\",\"GOSUMDB\":\"off\",\"GOTMPDIR\":\"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/temporary\",\"GOTOOLCHAIN\":\"local\",\"GOWORK\":\"off\",\"LANG\":\"C.UTF-8\",\"LC_ALL\":\"C.UTF-8\",\"PATH\":\"/mnt/development/toolchains/go1.27.4/go/bin:/usr/bin:/bin\",\"PYTHONDONTWRITEBYTECODE\":\"1\",\"TMPDIR\":\"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/compiler-tmp\",\"TZ\":\"UTC\",\"XDG_CACHE_HOME\":\"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/xdg-cache\",\"XDG_CONFIG_HOME\":\"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/xdg-config\",\"GOPATH\":\"/dev/shm/pinkha-c-journal68-sdk838-component-20261129-attempt1/gopath\"}")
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
PARENT_CUSTODY={'failed':False,'records':[[None,False,None] for _ in range(64)]}
PARENT_SIGNALS={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
LAST_SAMPLE=None
LAST_CHECKPOINT_SAMPLE=0.0
OUTPUT_CREATED=BUILD_CREATED=False
PRIMARY=TERMINAL=None
LOGICAL_ARGV=None
WORK_ROOT=None
BEFORE_PAIR=False
PAIR_FINAL_ATTEMPTED=False
CALLER_FAILED=False
PR_CLOSE=None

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

def owned_open(*args,**kwargs):
    need(not PARENT_CUSTODY['failed'],'no acquisition after parent custody failure')
    record=None
    missing=None
    for candidate in PARENT_CUSTODY['records']:
        if candidate[0] is None:
            record=candidate
            break
    try:
        need(record is not None,'bounded existing parent descriptor allowance')
        record[1]=False
        record[2]=None
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,PARENT_SIGNALS)
        try:
            try:
                record[0]=os.open(*args,**kwargs)
            except FileNotFoundError as error:
                missing=error
                raise
            os.set_inheritable(record[0],False)
            return record[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    except BaseException as error:
        # Only the same unambiguous open-ENOENT may serve absent(). A returned
        # descriptor or a different mask/registration error remains fatal.
        if error is not missing or record is None or record[0] is not None:
            PARENT_CUSTODY['failed']=True
        raise

def owned_close(fd):
    record=None
    try:
        for candidate in PARENT_CUSTODY['records']:
            if candidate[0] is not None and candidate[0]==fd:
                record=candidate
                break
        need(record is not None,'only this parent-owned descriptor may be closed')
        if record[1]:
            raise RuntimeError('uncertain parent descriptor is not retried')
        previous=signal.pthread_sigmask(signal.SIG_BLOCK,PARENT_SIGNALS)
        try:
            record[1]=True
            os.close(fd)
            record[0]=None
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    except BaseException as error:
        PARENT_CUSTODY['failed']=True
        if record is not None and record[2] is None:
            record[2]=error
        failure=RuntimeError('journal68 parent descriptor cleanup failed; '
                             'descriptor/uncertain/error records '+
                             repr(PARENT_CUSTODY['records']))
        failure.journal_parent_custody=PARENT_CUSTODY
        raise failure from error

def owned_cleanup(fds=None):
    first_error=None
    for record in reversed(PARENT_CUSTODY['records']):
        fd=record[0]
        if fd is None or (fds is not None and fd not in fds):
            continue
        try:
            owned_close(fd)
        except BaseException as error:
            if first_error is None:
                first_error=error
    if first_error is not None:
        PARENT_CUSTODY['failed']=True
        failure=RuntimeError('journal68 independent parent cleanup failed; '
                             'descriptor/uncertain/error records '+
                             repr(PARENT_CUSTODY['records']))
        failure.journal_parent_custody=PARENT_CUSTODY
        raise failure from first_error

def physical(path, flags, mode=0o600):
    path = Path(path)
    need(path.is_absolute() and str(PurePosixPath(str(path))) == str(path) and
         '..' not in path.parts and '\\' not in str(path),'canonical physical path')
    # Only records free on entry can belong to this serial walk. Existing caller
    # handles remain borrowed here, including the parent of an evidence writer.
    scope=[record for record in PARENT_CUSTODY['records'] if record[0] is None]
    try:
        if path == Path('/'):
            return owned_open('/',flags|os.O_CLOEXEC|os.O_NOFOLLOW,mode)
        fd = owned_open('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
        for part in path.parts[1:-1]:
            nxt = owned_open(part,os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW,dir_fd=fd)
            owned_close(fd)
            fd=nxt
        result=owned_open(path.name,flags|os.O_CLOEXEC|os.O_NOFOLLOW,mode,dir_fd=fd)
        # The result stays registered until this ancestor close has succeeded.
        owned_close(fd)
        return result
    except BaseException:
        # A failed open/restore or cancelled return still owns every new record.
        # Independent certain handles are attempted; uncertain numbers are not.
        owned_cleanup(tuple(record[0] for record in scope if record[0] is not None))
        raise

def metadata(path):
    fd=physical(path,os.O_PATH)
    try:
        return identity(os.fstat(fd))
    finally:
        owned_close(fd)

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
        owned_close(fd)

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
            owned_close(fd)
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
        finally:owned_close(fd)
        os.fsync(parent)
    finally:owned_close(parent)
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
        parent_before=identity(os.fstat(parent))
        need(parent_before[0]==2064 and parent_before[2:5]==[16832,0,0] and
             not os.fstatvfs(parent).f_flag&os.ST_RDONLY,
             'same privately owned physical evidence parent before creation')
        fd=owned_open(path.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=parent)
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
        owned_close(fd);fd=None
        os.fsync(parent)
        need(identity(os.fstat(parent))[:5]==parent_before[:5]==metadata(path.parent)[:5],
             'same evidence parent descriptor/name owner after write')
    finally:
        owned_cleanup((fd,parent))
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

def load_control(name, label):
    raw=control(name,CONTROL_PINS[name])
    module=types.ModuleType(label)
    module.__file__=str(PREP/name)
    exec(compile(raw,module.__file__,'exec'),module.__dict__)
    return module

def audit_controls(phase):
    global CALLER_FAILED
    try:
        now()
        rows=[]
        for path,expected in list(CONTROL_RECORDS.items()):
            raw,current=read_whole(path,2097152,expected)
            need(current==expected,'whole current caller control identity '+path)
            rows.append(current)
        shared=PR.audit_controls() if PR is not None else None
        result={'phase':phase,'callerControls':len(rows),
                'callerControlVectorSHA256':hashlib.sha256(canonical(rows)).hexdigest(),
                'sharedPrerequisiteControls':shared,'complete':True}
        need(len(INPUT_AUDITS)<16,'finite lifetime audit records')
        INPUT_AUDITS.append(result)
        return result
    except BaseException:
        # The exact delegated method is not a latch. Every exception is fatal
        # in this caller, including a failure after the paired after-pass.
        CALLER_FAILED=True
        raise

def model_admission():
    need(MODEL['schema']=='pinkha-journal68-sdk838-runtime-model-v1' and
         len(MODEL['packages'])==363 and len(MODEL['sourceFiles'])==2057 and
         len(MODEL['modules'])==36 and MODEL['selected']['package']==PACKAGE and
         MODEL['selected']['parentCount']==8 and MODEL['selected']['childCount']==60 and
         MODEL['selected']['eventCount']==68 and MODEL['selected']['runRegexp']==RUN_PATTERN,
         'whole current SDK838 journal graph and exact8+60 selection')
    need(MODEL['basis']['graph']==PR.packet['graph'] and
         MODEL['basis']['selection']==PR.packet['selection']==
         {k:CONTROL_PINS['selection.json'][k] for k in ('gitBlob','bytes','sha256')},
         'independent model/actual capture graph and selector pins')
    need(MODEL['selected']['parents']==[g['method'] for g in PR.selection['groups']] and
         MODEL['selected']['events']==[e for g in PR.selection['groups'] for e in g['events']] and
         PR.selection['anchoredFilter']==RUN_PATTERN and PR.selection['parallelCalls']==0 and
         len(MODEL['allDeclaredParents'])==28 and len(MODEL['oldParentsCompileOnly'])==20,
         'only new eight parents and sixty children; old methods compile only')
    ids={row['id'] for row in MODEL['packages']}
    paths={row['path'] for row in MODEL['sourceFiles']}
    need(len(ids)==363 and len(paths)==2057 and paths<=set(PR.public) and
         sorted(row['id'] for row in MODEL['packages'] if row['cgoFiles'])==['net','runtime/cgo'],
         'every direct file has an actual byte witness; only two original Cgo records')
    need(PR.cache is not None and PR.cache._selected is not None and
         [r['path'] for r in PR.cache._selected]==B.LOWER_PATHS and
         len(PR.cache._baseline_roots)==3,
         'pinned private cache context joins original ordered three-copy API')
    for spec,baseline,declared in zip(PR.cache._selected,PR.cache._baseline_roots,B.LOWER_SPECS):
        need(spec['path']==baseline['path']==declared['path'] and
             spec['rows']['']['destinationIdentity'][:5]==declared['owner'] and
             baseline['rootIdentity']==spec['rows']['']['destinationIdentity'],
             'exact original ordinary lower root and baseline')
    cgo={row['id']:row for row in MODEL['packages'] if row['cgoFiles']}
    need({row['ImportPath'] for row in PR.gnu_packet['exactMetadataPackages']}==set(cgo),
         'same exact two metadata packages as the successful shared GNU packet')
    for original in PR.gnu_packet['exactMetadataPackages']:
        current=cgo[original['ImportPath']]
        need(current['dir']==original['Dir'],'unchanged original Cgo package directory')
        for original_name,current_name in (('CgoFiles','cgoFiles'),('CFiles','cFiles'),
                ('SFiles','sFiles'),('HFiles','hFiles'),('CXXFiles','cxxFiles'),
                ('MFiles','mFiles'),('FFiles','fFiles')):
            need(current[current_name]==[original['Dir']+'/'+v for v in original[original_name]],
                 'current journal Cgo source membership equals actual GNU metadata')
        need(current['cgoFlags']=={'CFLAGS':original['CgoCFLAGS'],
             'CPPFLAGS':original['CgoCPPFLAGS'],'LDFLAGS':original['CgoLDFLAGS']} and
             original['CgoPkgConfig']==[],'same original Cgo flags and no pkg-config action')
    need(PR.gnu_packet['selectedSourceCounts']['total']==23 and
         PR.gnu_packet['selectedSourceCounts']['bytes']==44029,
         'complete actual shared23 original Cgo source declaration')
    for declared in PR.gnu_packet['selectedSources']:
        current=PR.public[declared['path']]
        need(current['bytes']==declared['bytes'] and current['sha256']==declared['sha256'],
             'all shared23 whole bytes already proven by the current journal input capture')
    return {'packages':363,'directSourceFiles':2057,'moduleIdentities':36,
            'selectedParents':8,'selectedChildren':60,'oldParentsCompileOnly':20,
            'normalCacheHitsAllowed':True,'wholeSourcePayloadReplayed':False,
            'CgoPackages':['net','runtime/cgo'],'defaultVet':True}

def source_roots():
    result={}
    for spec in B.READONLY_ROOTS:
        path=spec['path']
        if spec['name']=='controls':
            meta=metadata(path)
        elif spec['name'] in ('sdk','module','goroot'):
            need(path in PR.namespaces,'captured namespace for exact source role')
            meta=[int(x) for x in PR.namespaces[path]]
            need(metadata(path)==meta,'fresh exact captured source root')
            if spec['name']=='sdk':
                need(meta[:5]==SDK_OWNER,'same actual qualified SDK838 source owner')
        else:
            selected=next(x for x in PR.cache._selected if x['path']==path)
            meta=metadata(path)
            need(meta[:7]+meta[8:]==selected['rows']['']['destinationIdentity'],
                 'fresh ordinary cache root ten-field original identity')
            need(meta[:5]==next(x['owner'] for x in B.LOWER_SPECS if x['path']==path),
                 'original qualified lower owner')
        result[spec['name']]=meta
    need(len(result)==7,'seven closed source roots')
    return result

def exact_prep_members():
    expected=set(CONTROL_PINS)|LOCAL_DYNAMIC|{SELF.name}
    need(len(expected)==17,'fixed caller preparation membership')
    fd=physical(PREP,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        before=identity(os.fstat(fd))
        need(before[:5]==PREP_OWNER,'same actual installed preparation owner')
        found=set()
        with os.scandir(fd) as entries:
            for entry in entries:
                now()
                need(len(found)<17 and entry.name in expected and entry.name not in found,
                     'incremental exact preparation membership')
                st=os.stat(entry.name,dir_fd=fd,follow_symlinks=False)
                need(stat.S_ISREG(st.st_mode) and identity(st)[2:6]==[33152,0,0,1],
                     'each preparation member is one private ordinary control')
                found.add(entry.name)
        need(found==expected and identity(os.fstat(fd))==before==metadata(PREP),
             'whole unchanged preparation names and full11')
    finally:
        owned_close(fd)
    return {'path':str(PREP),'metadata':before,'members':sorted(found)}

def overlay_xattrs(fd):
    now()
    names=sorted(os.listxattr(fd))
    need(len(names)<=16 and sum(len(x) for x in names)<=4096,'finite artifact xattr names')
    result=[]
    for name in names:
        now()
        value=os.getxattr(fd,name)
        need(len(value)<=65536,'finite artifact xattr value')
        # No opaque/redirect/metacopy/origin/whiteout interpretation is borrowed
        # from arbitrary upper metadata. A simple generated cache is required.
        need(not name.startswith(('trusted.overlay.','user.overlay.')),
             'no overlay-specific shadow or redirection attributes in artifact path')
        result.append({'name':name,'bytes':len(value),
                       'sha256':hashlib.sha256(value).hexdigest(),
                       'base64':base64.b64encode(value).decode('ascii')})
    return result

def artifact_member(path,directory,expected10=None,expected_attrs=None):
    initial=metadata(path)
    need(initial[3:5]==[0,0] and not(initial[2]&0o6022) and
         (stat.S_ISDIR(initial[2]) if directory else
          stat.S_ISREG(initial[2]) and initial[5]==1 and 0<=initial[6]<=ONE_FILE_CAP),
         'metadata-only ordinary artifact admission before opening data descriptor')
    flags=os.O_RDONLY|os.O_NOATIME|(os.O_DIRECTORY if directory else 0)
    fd=physical(path,flags)
    try:
        before=identity(os.fstat(fd))
        need(before==initial,'artifact before/open full11 equality')
        need(before[3:5]==[0,0] and not(before[2]&0o6022) and
             (stat.S_ISDIR(before[2]) if directory else
              stat.S_ISREG(before[2]) and before[5]==1 and 0<=before[6]<=ONE_FILE_CAP),
             'ordinary privately owned generated/qualified cache member')
        if expected10 is not None:
            need(before[:7]+before[8:]==expected10,'exact original qualified lower identity')
        attrs=overlay_xattrs(fd)
        if expected_attrs is not None:
            need(attrs==expected_attrs,'exact original qualified lower xattrs')
        need(identity(os.fstat(fd))==before==metadata(path),
             'artifact descriptor/name full11 stable')
        return {'path':str(path),'metadata11':[str(x) for x in before],'xattrs':attrs}
    finally:
        owned_close(fd)

def cache_artifact(logical):
    root=str(BUILD/'cache-view')
    need(logical.startswith(root+'/'),'one exact mounted Go cache view')
    rel=logical[len(root)+1:]
    need(re.fullmatch(r'[0-9a-f]{2}/[0-9a-f]{64}-d',rel) and rel[:2]==rel[3:5],
         'literal current Go data-cache path and two-digit bucket')
    prefix=rel.split('/',1)[0]
    upper=BUILD/'cache-upper'
    need(owner5(upper)==DIRECTORIES[str(upper)],'owned upper root identity')
    upper_root=artifact_member(upper,True)
    witnesses=[upper_root]
    selected=None
    upper_dir=upper/prefix
    if not absent(upper_dir):
        witnesses.append(artifact_member(upper_dir,True))
        physical_leaf=upper/rel
        if not absent(physical_leaf):
            leaf=artifact_member(physical_leaf,False)
            need(leaf['metadata11'][0]=='31','owned tmpfs cache artifact')
            witnesses.append(leaf)
            selected={'logicalPath':logical,'origin':'owned','physicalPath':str(physical_leaf),
                      'metadata11':leaf['metadata11'],'xattrs':leaf['xattrs'],
                      'overlayPrecedence':'upper-first','witnesses':witnesses}
    if selected is None:
        # A missing upper name is accepted only along the already checked plain
        # root/bucket. No lower payload is opened or rehashed.
        for spec,baseline in zip(PR.cache._selected,PR.cache._baseline_roots):
            if rel not in spec['rows']:
                continue
            row=spec['rows'][rel]
            need(row['kind']=='file','qualified lower member is ordinary data')
            prior=[]
            for part in ('',prefix,rel):
                recorded=spec['rows'][part]
                path=Path(spec['path'])/part
                got=artifact_member(path,recorded['kind']=='directory',
                    recorded['destinationIdentity'],baseline['actualCopyXattrs'].get(part,[]))
                prior.append(got)
            leaf=prior[-1]
            selected={'logicalPath':logical,'origin':'qualified-lower',
                      'physicalPath':leaf['path'],'metadata11':leaf['metadata11'],
                      'xattrs':leaf['xattrs'],'bytes':row['destinationIdentity'][6],
                      'sha256':row['sha256'],'qualifiedRoot':spec['path'],
                      'overlayPrecedence':'upper-first-then-declared-lower-order',
                      'witnesses':witnesses+prior,'cachePayloadBytesRead':0}
            break
    need(selected is not None,'actual artifact exists in ordered admitted cache')
    # Recheck every consulted physical witness and upper-name decision after the
    # finite lookup. The complete final cache pass remains independently required.
    for witness in selected['witnesses']:
        need([str(x) for x in metadata(witness['path'])]==witness['metadata11'],
             'stable artifact lookup identity')
    if selected['origin']=='qualified-lower':
        need(absent(upper/rel),'no upper shadow appeared during lower artifact proof')
    return selected

def observed_artifact(path,work):
    now()
    need(WORK_ROOT is not None and work==WORK_ROOT and type(path) is str and
         len(path)<=4096 and str(PurePosixPath(path))==path and
         '..' not in PurePosixPath(path).parts and '\\' not in path,
         'literal generated artifact path under one witnessed Go work root')
    if path.startswith(work+'/'):
        # The work directory is generated by this one closed command. The
        # trusted BUILD and temporary parents were independently owned before it.
        need(owner5(BUILD/'temporary')==DIRECTORIES[str(BUILD/'temporary')],
             'same generated-work parent')
        row=artifact_member(path,False)
        need(row['metadata11'][0]=='31','ordinary generated work file on owned tmpfs')
        value={'logicalPath':path,'origin':'owned','physicalPath':path,
               'metadata11':row['metadata11'],'xattrs':row['xattrs'],
               'overlayPrecedence':None,'witnesses':[row]}
    else:
        value=cache_artifact(path)
    if path in ARTIFACTS:
        need(value==ARTIFACTS[path],'all repeated artifact references have one exact proof')
    else:
        need(len(ARTIFACTS)<4096,'bounded distinct actual generated artifacts')
        ARTIFACTS[path]=copy.deepcopy(value)
    return copy.deepcopy(value)

def generated_read(path,maximum):
    need(WORK_ROOT is not None and path.startswith(WORK_ROOT+'/') and
         maximum<=2097152,'only bounded owned generated proof payloads')
    observed_artifact(path,WORK_ROOT)
    raw,pin=read_whole(path,maximum)
    need([str(x) for x in pin['metadata']]==ARTIFACTS[path]['metadata11'],
         'generated proof bytes join current artifact identity')
    return raw,pin

def keep_generated(path,raw,pin):
    need(path==pin['path'] and raw is not None and len(raw)==pin['bytes'] and
         hashlib.sha256(raw).hexdigest()==pin['sha256'],'same genuine generated proof')
    target=OUTPUT/'evidence'/('generated-'+hashlib.sha256(path.encode()).hexdigest()+'.bin')
    need(absent(target),'one retained copy of each actual generated proof')
    return write_new(target,raw,2097152)

def final_artifact_audit():
    count=0
    for path,expected in list(ARTIFACTS.items()):
        now()
        actual=observed_artifact(path,WORK_ROOT)
        need(actual==expected,'final exact ordinary artifact and ordered cache provenance')
        count+=1
    return {'artifacts':count,
            'canonicalProofSHA256':hashlib.sha256(canonical(ARTIFACTS)).hexdigest(),
            'allCurrentMetadataAndOverlayPrecedenceExact':True,
            'qualifiedLowerPayloadBytesRead':0}

def parent_mount_check():
    need(B.namespace_ids()==PARENT_NS,'parent namespaces unchanged after child closure')
    rows=B.mountinfo()
    digest=hashlib.sha256(('\n'.join(r['raw'] for r in rows)+'\n').encode()).hexdigest()
    need(digest==PARENT_MOUNT_HASH,'complete parent mount table unchanged')
    need(B.containing_mount(rows,str(BUILD))==SHM_MOUNT,'parent has no leaked child build mount')
    return {'namespacesUnchanged':True,'mountinfoSHA256':digest,'childMountsInParent':False}

def boundary_qualification(request_pin,request,python_pin,actual_argv):
    raw,ready_pin=read_whole(OUTPUT/'boundary-ready.json',131072)
    ready=parse(raw)
    need(ready['schema']=='pinkha-journal68-no-egress-ready-v1' and
         ready['status']=='READY_NO_EGRESS_READONLY_INPUTS_BEFORE_GO_EXEC_NOT_TEST_ACCEPTANCE',
         'actual journal boundary READY protocol')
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
                                  'metadata':CONTROL_RECORDS[str(PREP/'journal_boundary.py')]['metadata']},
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
    need(len(mounts)==7 and {r['name'] for r in mounts}==set(request['sourceRoots']),
         'seven exact immutable source/control/lower mounts')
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
    output_mount=ready['physicalOutputMount']
    original_output=B.containing_mount(B.mountinfo(),str(OUTPUT))
    need(output_mount['mountPoint']==str(OUTPUT) and
         output_mount['fileSystemType']==original_output['fileSystemType']=='ext4' and
         output_mount['majorMinor']==original_output['majorMinor'] and
         output_mount['root']==B.expected_bind_root(str(OUTPUT),original_output) and
         {'rw','nosuid','nodev','noexec','noatime'}<=set(output_mount['options']) and
         B.private_mount(output_mount) and ready['fixturePath']==str(FIXTURES) and
         ready['fixtureDevice']==2064,'physical writable DB/evidence output with no execution')
    actual_system=ready['systemMounts']
    need(len(actual_system)==len(request['systemReadonlyRoots']) and
         {r['path'] for r in actual_system}=={r['path'] for r in request['systemReadonlyRoots']},
         'exact actual GNU5 system mounts')
    for r in actual_system:
        expected=next(x for x in request['systemReadonlyRoots'] if x['path']==r['path'])
        need({k:r[k] for k in expected}==expected,'same whole observed GNU mount identity/role')
        m=r['mount']
        original=B.containing_mount(B.mountinfo(),r['path'])
        need(m['mountPoint']==r['path'] and {'ro','nosuid','nodev','noatime'}<=set(m['options']) and
             'rw' not in m['options'] and B.private_mount(m) and
             ('noexec' not in m['options'] if r['executable'] else 'noexec' in m['options']) and
             m['majorMinor']==original['majorMinor'] and
             m['root']==B.expected_bind_root(r['path'],original),
             'actual read-only current GNU5 public boundary')
    cache=ready['cacheOverlay']
    options='lowerdir='+B.LOWER_OPTION+',upperdir='+str(BUILD/'cache-upper')+(
        ',workdir='+str(BUILD/'cache-work')+',index=off,metacopy=off,redirect_dir=nofollow')
    cm=cache['mount']
    need(cache['lowers']==B.LOWER_PATHS and cache['upper']==str(BUILD/'cache-upper') and
         cache['work']==str(BUILD/'cache-work') and cache['requestedOptions']==options and
         cache['noLowerPayloadCopy'] is True and cm['mountPoint']==str(BUILD/'cache-view') and
         cm['fileSystemType']=='overlay' and cm['mountSource']=='overlay' and cm['root']=='/' and
         {'rw','nosuid','nodev','noexec','noatime'}<=set(cm['options']) and B.private_mount(cm),
         'one original ordered three-lower cache with fresh RAM upper/work')
    values={}
    for option in cm['superOptions']:
        if '=' in option:
            key,value=option.split('=',1)
            need(key not in values,'unique actual overlay super option')
            values[key]=B.unescape_mount_field(value)
    need(values.get('lowerdir')==B.LOWER_OPTION and
         values.get('upperdir')==str(BUILD/'cache-upper') and
         values.get('workdir')==str(BUILD/'cache-work') and
         all(k not in values or values[k]==v for k,v in
             (('index','off'),('metacopy','off'),('redirect_dir','nofollow'))),
         'actual kernel overlay paths and no contradictory interpretation')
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
    for key in ('capturePrimary','captureQualification','captureOriginalTool',
                'testEntryRequest','testShim','gnuObservation','originReceipt','selection'):
        need(ready[key]==request[key],'current prerequisite/entry pin passed through child '+key)
    return {'ready':ready_pin,'started':started_pin,'result':result_pin,
            'normalGroupClosure':True,'samePIDGoHandoff':True,'negativeControls':15,
            'noSocketExceptions':True,'parentAfter':parent_mount_check(),
            'oldPIDReprobe':False},ready

def test_entry_qualification(boundary,ready,request_pin,request,environment):
    global WORK_ROOT
    raw,pin=read_whole(OUTPUT/'test-entry-ready.json',65536)
    value=parse(raw)
    need(value['schema']=='pinkha-journal68-test-entry-ready-v2' and
         value['status']=='PRE_EXEC_ONLY_REQUIRES_ORIGINAL68_EVENTS_AND_NORMAL_GROUP_CLOSURE' and
         value['request']==request_pin and value['boundaryReady']==boundary['ready'] and
         pin3(value['shimSource'])==request['shimSource'] and
         pin3(value['boundarySource'])==request['boundarySource'] and
         pin3(value['gnuCoreSource'])==request['gnuCoreSource'],
         'whole original shim/request/boundary/control receipt')
    need(value['shimSource']['metadata']==CONTROL_RECORDS[str(PREP/'journal_test_exec.py')]['metadata'] and
         value['boundarySource']['metadata']==CONTROL_RECORDS[str(PREP/'journal_boundary.py')]['metadata'] and
         value['gnuCoreSource']['metadata']==CONTROL_RECORDS[str(PREP/'gnu_inputs.py')]['metadata'],
         'same exact three shim control identities')
    need(value['originalGoLeader']==ready['owner'] and
         value['process']['ppid']==ready['owner']['pid'] and
         value['process']['pgid']==value['process']['sid']==ready['owner']['pid'] and
         value['process']['pid']!=ready['owner']['pid'] and value['process']['startTicks']>0,
         'actual test shim is a separate owned child in the closed Go group')
    need(value['namespaces']==ready['afterNamespaces'] and
         value['restrictedStatus']==ready['restrictedStatus'] and
         value['samePIDExecOnly'] is True and value['execCountAtReceipt']==0 and
         value['children']==0 and value['testOrRuntimeAcceptance'] is False,
         'same inherited namespace/policy with one generated-test descriptor exec')
    std=value['standardDescriptors']
    need([r['fd'] for r in std]==[0,1,2] and std[0]['target']=='/dev/null' and
         all(re.fullmatch(r'pipe:\[[0-9]+\]',r['target']) for r in std[1:]),'actual Go test converter pipes, never a socket')
    expected_env=dict(environment)
    expected_env['PATH']=CHILD_ENV['GOROOT']+'/bin:'+environment['PATH']
    expected_env['PWD']=str(SOURCE/'internal'/'migrationintent')
    after_env=dict(expected_env);after_env['TMPDIR']=str(FIXTURES)
    need(value['environmentBefore']==expected_env and value['environmentAfter']==after_env and
         value['fixturePath']==str(FIXTURES) and value['fixtureDevice']==2064 and
         value['fixtureOwner']==DIRECTORIES[str(FIXTURES)] and
         value['selection']==pin3(PR.selection_pin) and value['permittedRuntime']==PR.permitted_runtime,
         'exact installed Go PATH/PWD transformation and physical DB-only TMPDIR change')
    binary=value['binary']
    need(re.fullmatch(re.escape(str(BUILD/'temporary'))+
         r'/go-build[0-9]+/b[0-9]{3}/migrationintent\.test',binary['path']) and
         binary['bytes']<=ONE_FILE_CAP and binary['metadata'][0]==31 and
         binary['metadata'][3:6]==[0,0,1] and binary['metadata'][2]&0o100 and
         not(binary['metadata'][2]&0o7022),'one genuine bounded RAM executable')
    WORK_ROOT=str(Path(binary['path']).parent.parent)
    observed_artifact(binary['path'],WORK_ROOT)
    got_raw,got=read_whole(binary['path'],ONE_FILE_CAP,binary)
    del got_raw
    need(got==binary and value['binaryPayloadBytesRead']==binary['bytes'] and
         0<=value['additionalGeneratedELFRangeBytesRead']<=8388608,
         'whole same generated binary after normal group closure')
    elf=value['binaryELF']
    need((elf['interpreter'] is None or elf['interpreter'] in PR.permitted_runtime['interpreterPaths']) and
         set(elf['neededNames'])<=set(PR.permitted_runtime['neededNames']) and
         not elf['declaredDynamicStrings'].get('rpath') and
         not elf['declaredDynamicStrings'].get('runpath'),
         'generated ELF uses only the actual admitted loader/needed names')
    flags=['-test.paniconexit0','-test.v=test2json','-test.count=1',
           '-test.parallel=1','-test.timeout=2m0s','-test.run='+RUN_PATTERN]
    need(value['actualTestArgv']==[binary['path'],*flags],
         'exact unchanged test controls after Go duration normalization')
    return value,pin

def executed_control_audit(pins):
    rows=[]
    for pin in pins:
        raw,current=read_whole(pin['path'],67108864,pin)
        need(B.without_atime(current['metadata'])==B.without_atime(pin['metadata']),
             'executed Python/library all non-atime metadata unchanged')
        rows.append({'before':pin,'after':current,
                     'atimeMayChangeByOrdinaryExecutionOrDlopen':True})
    return rows

def retained_audit():
    now()
    seen=set()
    for pin in list(RETAINED):
        need(pin['path'] not in seen,'one original retained artifact record')
        seen.add(pin['path'])
        raw,current=read_whole(pin['path'],max(4194304,LOG_CAP),pin)
        need(current==pin,'all retained artifacts whole bytes and full11 unchanged')
    return {'artifacts':len(seen),'allWholePinsAndFull11Exact':True,
            'pinsSHA256':hashlib.sha256(canonical(RETAINED)).hexdigest()}

def close_prerequisites(require_complete=False):
    global PR_CLOSE,CALLER_FAILED
    if PR is None:
        need(not require_complete,'no positive closure without the prerequisite owner')
        return None
    try:
        PR_CLOSE=PR.close()
        need(type(PR_CLOSE) is dict and
             PR_CLOSE['schema']=='pinkha-journal68-sdk838-gnu8-prerequisites-close-v1' and
             PR_CLOSE['closed'] is True and PR_CLOSE['allClosed'] is True and
             PR_CLOSE['closeErrors']==[],
             'explicit positive closure of shared Reader and borrowed SDK iterator')
        if PR_CLOSE['failed']:
            CALLER_FAILED=True
        if require_complete:
            need(not CALLER_FAILED and PR_CLOSE['failed'] is False and
                 PR_CLOSE['completedPairs']==1 and PR_CLOSE['awaitingAfter'] is False and
                 PR_CLOSE['cachePairComplete'] is True and
                 PR_CLOSE['readerDescriptorCustody']['closed'] is True and
                 PR_CLOSE['readerDescriptorCustody']['allClosed'] is True and
                 PR_CLOSE['readerDescriptorCustody']['failed'] is False and
                 PR_CLOSE['sdkIteratorCustody']['allClosed'] is True,
                 'closed successful original cache/current-input pair without uncertainty')
        return copy.deepcopy(PR_CLOSE)
    except BaseException:
        CALLER_FAILED=True
        raise

def paired_after():
    global PAIR_FINAL_ATTEMPTED,CALLER_FAILED
    need(PR is not None and BEFORE_PAIR and PR.needs_after and not PAIR_FINAL_ATTEMPTED,
         'exactly one required original cache/input after-pass')
    PAIR_FINAL_ATTEMPTED=True
    try:
        result=PR.verify_after()
        need(PR.summary()['completedPairs']==1 and not PR.summary()['failed'] and
             not PR.needs_after,'whole immutable input/cache pair complete')
        return result
    except BaseException:
        CALLER_FAILED=True
        raise

def final_retention(result):
    global PHASE,DEADLINE,PRIMARY,TERMINAL
    PHASE='final retention'
    DEADLINE=min(time.monotonic()+60,ABSOLUTE)
    B.DEADLINE=DEADLINE
    need(not CALLER_FAILED,'no caught source/control failure may become success')
    resources(stable=True)
    audit_controls('before final receipts')
    artifact=final_artifact_audit()
    proof=write_new(OUTPUT/'artifact-provenance.json',canonical({
        'schema':'pinkha-journal68-current-artifact-provenance-v1',
        'status':'PROVISIONAL_REQUIRES_FINAL_INPUT_PAIR_AND_ORIGINAL_JOB',
        'work':WORK_ROOT,'artifacts':ARTIFACTS,'summary':artifact}),4194304)
    result['status']='PROVISIONAL_REQUIRES_PAIRED_FINAL_INPUTS_ORIGINAL_SUCCESSFUL_JOB_AND_STDOUT'
    result['prerequisitesBeforeFinal']=PR.summary()
    result['inputAudits']=copy.deepcopy(INPUT_AUDITS)
    result['artifactProvenance']=proof
    result['resourcesBeforeFinal']=LAST_SAMPLE
    result['observedResourcePeaks']=dict(PEAKS)
    result['sampledResources']=list(SAMPLES)
    result['commands']=copy.deepcopy(LEDGER)
    result['scope']='Only the eight selected journal parents and sixty children. No native/current-map/account/cloud/Apple authority.'
    PRIMARY=write_new(OUTPUT/'receipt.json',canonical(result),4194304)
    retained=retained_audit()
    terminal={'schema':'pinkha-journal68-terminal-candidate-v2',
        'status':'CANDIDATE_REQUIRES_ORIGINAL_EXIT0_FINAL_STDOUT_AND_POST_PERSISTENCE_INPUT_PAIR',
        'primary':PRIMARY,'artifactProvenance':proof,
        'retainedBeforeTerminal':retained,'selectedParents':8,'selectedChildren':60,
        'oldMethodEvents':0,'actualGroupClosedNormally':True,
        'parentAfter':parent_mount_check(),'resourcesBeforeTerminal':resources(stable=True),
        'pairedAfterStillMandatory':True,'runtimeOrTestAcceptance':False}
    TERMINAL=write_new(OUTPUT/'terminal-candidate.json',canonical(terminal),65536)
    # All target evidence writes have completed. Neither receipt can admit itself.
    # The final shared/cache pair and current generated artifacts now qualify the
    # complete lifetime, including the persistence above.
    paired_after()
    final_artifacts=final_artifact_audit()
    controls=audit_controls('after final receipts and prerequisite pair')
    prerequisite_close=close_prerequisites(require_complete=True)
    need(not CALLER_FAILED and PR.summary()['status']=='PAIRED_CURRENT_INPUT_AND_CACHE_METADATA_COMPLETE',
         'fatal delegated-control failures and complete final paired proof')
    membership=exact_prep_members()
    retained=retained_audit()
    end=resources(stable=True)
    parent=parent_mount_check()
    need(B.self_fds()==[0,1,2] and not PARENT_CUSTODY['failed'] and
         all(record[0] is None for record in PARENT_CUSTODY['records']),
         'all owned caller descriptors positively closed without custody failure before terminal stdout')
    return {'schema':'pinkha-journal68-qualified-controller-stdout-v2',
        'status':'PASS_JOURNAL68_COMPONENT_ONLY_DEFAULT_VET_NO_NATIVE_ACCEPTANCE',
        'primary':PRIMARY,'terminalCandidate':TERMINAL,'artifactProvenance':proof,
        'qualifiedTerminalGate':{'pairedImmutableInputsAndCacheComplete':True,
            'allCallerControlsExact':True,'allCurrentArtifactsExact':True,
            'allRetainedWholePinsAndFull11Exact':True,'postPersistenceResourcesExact':True,
            'allOwnedGroupsPositivelyAbsent':True,'parentNamespaceMountsUnchanged':True,
            'allOwnedDescriptorsClosed':True},
        'prerequisiteSummary':PR.summary(),'prerequisiteClose':prerequisite_close,
        'finalArtifactAudit':final_artifacts,
        'finalControls':controls,'preparationMembership':membership,
        'finalRetainedAudit':retained,'parentAfter':parent,
        'selectedParents':8,'selectedChildren':60,'totalEvents':68,'oldMethodEvents':0,
        'defaultVet':True,'CGO_ENABLED':'1','normalCacheHitsAllowed':True,
        'resourcesAfterFinalReceipts':end,'futureNativeGrant':False,
        'seconds':time.monotonic()-START}

def failure_retention(error):
    global PHASE,DEADLINE,CALLER_FAILED,PAIR_FINAL_ATTEMPTED
    CALLER_FAILED=True
    failed_phase=PHASE
    prerequisite_exception_custody=copy.deepcopy(
        getattr(error,'journal_prerequisite_custody',None))
    PHASE='failure retention'
    DEADLINE=min(time.monotonic()+60,ABSOLUTE)
    if B is not None:B.DEADLINE=DEADLINE
    pair_error=None
    if PR is not None and BEFORE_PAIR and PR.needs_after and not PAIR_FINAL_ATTEMPTED:
        PAIR_FINAL_ATTEMPTED=True
        try:
            PR.verify_after()
        except BaseException as exc:
            pair_error=(type(exc).__name__+': '+str(exc))[:1024]
    close_error=None
    try:
        close_prerequisites()
    except BaseException as exc:
        close_error=(type(exc).__name__+': '+str(exc))[:1024]
    commands=[{k:r.get(k) for k in ('pid','pgid','exitCode','stopReason','processGroupAbsent',
        'forcedCleanup','signals','cleanupErrors','seconds')} for r in LEDGER[:1]]
    observed={'schema':'pinkha-journal68-terminal-failure-v2','status':'FAIL_UNQUALIFIED',
        'failure':(type(error).__name__+': '+str(error))[:2048],
        'phase':failed_phase[:256],'commands':commands,
        'resourcePeaksObserved':dict(PEAKS),'lastResourceSample':LAST_SAMPLE,
        'completedInputAudits':copy.deepcopy(INPUT_AUDITS),
        'observedUnqualifiedTestCounts':dict(AUDIT.OBSERVED_TEST_COUNTS) if AUDIT else {},
        'primary':PRIMARY,'terminalCandidate':TERMINAL,
        'requiredPairAttempted':PAIR_FINAL_ATTEMPTED,'requiredPairError':pair_error,
        'prerequisites':PR.summary() if PR is not None else None,
        'prerequisiteExceptionCustody':prerequisite_exception_custody,
        'prerequisiteClose':copy.deepcopy(PR_CLOSE),'prerequisiteCloseError':close_error,
        'allLaunchedGroupsPositivelyAbsent':all(r.get('processGroupAbsent') is True for r in LEDGER),
        'createdPaths':CREATED[:2048],'allObservedTestsUnqualified':True,
        'scope':'Failure evidence only; no method/package/native acceptance.',
        'seconds':time.monotonic()-START}
    saved=None;retention_error=None
    if OUTPUT_CREATED:
        try:
            raw=canonical(observed)
            need(len(raw)<=262144,'bounded complete failure-only diagnostics')
            saved=write_new(OUTPUT/'terminal-failure.json',raw,262144,failure=True)
        except BaseException as exc:
            retention_error=(type(exc).__name__+': '+str(exc))[:1024]
    return {'schema':'pinkha-journal68-qualified-controller-stdout-v2',
        'status':'FAIL_UNQUALIFIED','phase':failed_phase,
        'failure':observed['failure'],'terminalFailure':saved,'retentionError':retention_error,
        'requiredPairAttempted':PAIR_FINAL_ATTEMPTED,'requiredPairError':pair_error,
        'allLaunchedGroupsPositivelyAbsent':observed['allLaunchedGroupsPositivelyAbsent'],
        'launchedGroups':len(LEDGER),'primary':PRIMARY,'terminalCandidate':TERMINAL,
        'prerequisiteExceptionCustody':prerequisite_exception_custody,
        'prerequisiteClose':copy.deepcopy(PR_CLOSE),'prerequisiteCloseError':close_error,
        'futureNativeGrant':False}

def main():
    global B,OWNER,PR,PR_MODULE,AUDIT,PREP_OWNER,PHASE,PARENT_NS,PARENT_MOUNT_HASH,SHM_MOUNT
    global MODEL,BEFORE_PAIR,LOGICAL_ARGV
    need(sys.platform=='linux' and os.uname().machine=='aarch64' and
         os.uname().nodename=='torah-social' and os.getuid()==os.geteuid()==0 and
         sys.flags.isolated==1 and not sys.flags.optimize and sys.dont_write_bytecode,
         'fixed isolated existing-root aarch64 controller')
    need(len(sys.argv)==13 and sys.argv[1::2]==[
        '--source-bytes','--source-sha256','--source-git-blob','--preparation-inode',
        '--inputs-bytes','--inputs-sha256'] and
        re.fullmatch('[1-9][0-9]{0,7}',sys.argv[2]) and
        re.fullmatch('[0-9a-f]{64}',sys.argv[4]) and
        re.fullmatch('[0-9a-f]{40}',sys.argv[6]) and
        re.fullmatch('[1-9][0-9]{0,19}',sys.argv[8]) and
        re.fullmatch('[1-9][0-9]{0,5}',sys.argv[10]) and int(sys.argv[10])<=65536 and
        re.fullmatch('[0-9a-f]{64}',sys.argv[12]),
        'closed self pin, actual installed owner and independent actual input manifest pin')
    need(os.path.abspath(__file__)==str(SELF),'fixed installed controller path')
    os.umask(0o077)
    # A new parent process keeps its original effective soft limit; the existing
    # f9 child can lower its inherited hard ceilings after dropping capabilities.
    resource.setrlimit(resource.RLIMIT_AS,(PARENT_AS,CHILD_AS))
    resource.setrlimit(resource.RLIMIT_NOFILE,(64,256))
    resource.setrlimit(resource.RLIMIT_FSIZE,(134217728,134217728))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    for sig in (signal.SIGTERM,signal.SIGINT,signal.SIGALRM):
        signal.signal(sig,interrupted)
    signal.setitimer(signal.ITIMER_REAL,max(.001,ABSOLUTE-time.monotonic()))
    PREP_OWNER=[2064,int(sys.argv[8]),16832,0,0]
    need(owner5(PREP)==PREP_OWNER and owner5(EVIDENCE_PARENT)==EVIDENCE_PARENT_OWNER,
         'actual exclusive installed preparation owner and fixed physical DEV parent')
    need(absent(OUTPUT) and absent(BUILD),'fresh output/build never reused')
    control(SELF.name,{'bytes':int(sys.argv[2]),'sha256':sys.argv[4],'gitBlob':sys.argv[6]})
    B=load_control('journal_boundary.py','journal68_exact_boundary')
    B.DEADLINE=DEADLINE
    OWNER=load_control('owned_commands.py','journal68_unchanged_f9')
    need(OWNER.STOP_SIGNALS=={signal.SIGTERM,signal.SIGINT},'unchanged f9 signal policy')
    need(B.self_fds()==[0,1,2] and not PARENT_CUSTODY['failed'] and
         all(record[0] is None for record in PARENT_CUSTODY['records']),
         'no unknown or uncertain inherited descriptor before prerequisite/runtime work')
    PARENT_NS=B.namespace_ids()
    rows=B.mountinfo()
    PARENT_MOUNT_HASH=hashlib.sha256(('\n'.join(r['raw'] for r in rows)+'\n').encode()).hexdigest()
    SHM_MOUNT=B.containing_mount(rows,str(BUILD))
    need(SHM_MOUNT['raw']==SHM_MOUNT_RAW and owner5('/dev/shm')==SHM_OWNER and
         'noexec' not in SHM_MOUNT['options'],'original observed executable tmpfs identity')
    PHASE='initial resource and original prerequisite admission'
    initial=resources(initial=True)
    input_pin={'path':str(PREP/'runtime-inputs.json'),
               'bytes':int(sys.argv[10]),'sha256':sys.argv[12]}
    control('runtime-inputs.json',input_pin)
    PR_MODULE=load_control('journal_prerequisites.py','journal68_exact_prerequisite_adapter')
    PR=PR_MODULE.JournalPrerequisites(input_pin,checkpoint)
    # Constructor admission verifies the original successful current838 capture, GNU8 and
    # original byte-cache jobs before any output or command exists.
    for name in LOCAL_DYNAMIC-{'runtime-inputs.json'}:
        pin=next((x for x in PR.input_pins.values() if x['path']==str(PREP/name)),None)
        need(pin is not None,'original dynamic job/qualification has an independent qualified pin')
        control(name,pin3(pin))
    for name in CONTROL_PINS:
        if str(PREP/name) not in CONTROL_RECORDS:control(name,CONTROL_PINS[name])
    MODEL=parse(control('runtime-model.json',CONTROL_PINS['runtime-model.json']))
    model=model_admission()
    AUDIT=load_control('journal_build_audit.py','journal68_actual_observed_build_audit')
    membership=exact_prep_members()
    audit_controls('before paired immutable input admission')
    PR.verify_before()
    BEFORE_PAIR=True
    roots=source_roots()
    python_path=os.readlink('/proc/self/exe')
    python_meta=metadata(python_path)
    need(stat.S_ISREG(python_meta[2]) and 0<python_meta[6]<=ONE_FILE_CAP,
         'bounded current Python executable')
    python_raw,python_pin=read_whole(python_path,ONE_FILE_CAP)
    need(python_raw[:4]==b'\x7fELF','current Python is an actual ELF tool')
    del python_raw
    library_meta=metadata(B.LIBRARY)
    library_raw,library_pin=read_whole(B.LIBRARY,8388608,
        {'bytes':library_meta[6],'sha256':B.LIBRARY_SHA256})
    need(library_raw[:4]==b'\x7fELF','pinned actual seccomp ELF library')
    del library_raw
    go=PR.public[B.GO]
    driver={'path':go['path'],'bytes':go['bytes'],'sha256':go['sha256'],
            'metadata':[int(x) for x in go['metadata11']]}
    need(driver['bytes']==B.GO_BYTES and driver['sha256']==B.GO_SHA256,
         'original admitted Go driver from current capture')
    resources(initial=True)
    PHASE='exclusive runtime preparation'
    for path in (OUTPUT,OUTPUT/'evidence',FIXTURES,BUILD,
                 *[BUILD/name for name in ('cache-upper','cache-work','cache-view',
                      'temporary','compiler-tmp','xdg-cache','xdg-config','gopath')]):
        mkdir_owned(path)
    need(len(DIRECTORIES)==12,'twelve exact fresh owned runtime directories')
    env=dict(CHILD_ENV)
    if 'HOME' in os.environ:env['HOME']=os.environ['HOME']
    parent=current_parent()
    shim_request={'schema':'pinkha-journal68-test-entry-request-v2',
        'shimSource':pin3(CONTROL_RECORDS[str(PREP/'journal_test_exec.py')]),
        'boundarySource':pin3(CONTROL_RECORDS[str(PREP/'journal_boundary.py')]),
        'gnuCoreSource':pin3(CONTROL_RECORDS[str(PREP/'gnu_inputs.py')]),
        'parentProcess':parent,'compilerEnvironment':env,
        'ownedDirectories':dict(DIRECTORIES),'selection':pin3(PR.selection_pin),
        'permittedRuntime':copy.deepcopy(PR.permitted_runtime),
        'gnuObservation':pin3(PR.gnu_summary['observation'])}
    shim_request_pin=write_new(OUTPUT/'test-entry-request.json',canonical(shim_request),65536)
    request={'schema':'pinkha-journal68-no-egress-request-v1',
        'wrapperSource':pin3(CONTROL_RECORDS[str(PREP/'journal_boundary.py')]),
        'logicalArgv':None,'environment':env,'parentNamespaces':PARENT_NS,
        'parentProcess':parent,'sourceRoots':roots,'ownedDirectories':dict(DIRECTORIES),
        'driver':driver,'python':python_pin,'library':library_pin,
        'capturePrimary':pin3(PR.capture_primary),
        'captureQualification':PR.capture_qualification_pin,
        'captureOriginalTool':PR.capture_original_pin,
        'tmpfsParent':{'path':'/dev/shm','owner':SHM_OWNER,'mount':SHM_MOUNT},
        'parentMountinfoSHA256':PARENT_MOUNT_HASH,
        'testEntryRequest':pin3(shim_request_pin),'testShim':shim_request['shimSource'],
        'systemReadonlyRoots':copy.deepcopy(PR.system_roots),
        'gnuObservation':shim_request['gnuObservation'],
        'originReceipt':pin3(PR.cache.input_pins['originReceipt']),
        'selection':pin3(PR.selection_pin)}
    LOGICAL_ARGV=B.journal_logical_argv(request)
    request['logicalArgv']=LOGICAL_ARGV
    request_pin=write_new(OUTPUT/'request.json',canonical(request),65536)
    actual_argv=[python_path,'-I','-B','-c',BOOTSTRAP,str(PREP/'journal_boundary.py'),
        str(CONTROL_PINS['journal_boundary.py']['bytes']),
        CONTROL_PINS['journal_boundary.py']['sha256'],str(OUTPUT/'request.json'),
        str(request_pin['bytes']),request_pin['sha256']]
    PHASE='sole f9 Go command with default vet and exact journal68'
    sample=resources(stable=True)
    dev=os.statvfs('/mnt/development')
    need(sample['evidenceChargedBytes']+LOG_CAP+FINAL_RESERVE+65536<=EVIDENCE_CAP and
         dev.f_bavail*dev.f_frsize>=DEV_LIVE+LOG_CAP+FINAL_RESERVE+65536,
         'reserve the sole original f9 log, directory and final evidence before command')
    log_path,row=OWNER.run(OUTPUT/'command',actual_argv,SOURCE,env,480,observe,save,digest,LEDGER)
    PHASE='post-closure current artifact and exact68-event qualification'
    parent_mount_check()
    boundary,ready=boundary_qualification(request_pin,request,python_pin,actual_argv)
    shim,shim_pin=test_entry_qualification(boundary,ready,shim_request_pin,shim_request,env)
    raw,log_pin=read_whole(log_path,LOG_CAP)
    need(row['logSHA256']==log_pin['sha256'],'original f9 whole log hash')
    RETAINED.extend([log_pin,boundary['ready'],shim_pin])
    exec_prefix=shlex.split(LOGICAL_ARGV[LOGICAL_ARGV.index('-exec')+1])
    build=AUDIT.audit(MODEL,env,raw,shim,exec_prefix,PR.gnu['inputLedger']['files'],
        {'checkpoint':checkpoint,'read':generated_read,'keep':keep_generated,
         'artifact':observed_artifact})
    executed=executed_control_audit([python_pin,library_pin])
    audit_controls('after one normally closed Go command')
    resources(stable=True)
    result={'schema':'pinkha-journal68-component-receipt-v2',
        'controllerSource':CONTROL_RECORDS[str(SELF)],'sourceControls':dict(CONTROL_RECORDS),
        'preparationMembership':membership,'model':model,'sourceRoots':roots,
        'initialResources':initial,'boundary':boundary,'testEntry':shim_pin,
        'actualBuild':build,'originalLog':log_pin,'logicalArgv':LOGICAL_ARGV,
        'environment':env,'executedControlTools':executed,
        'policy':{'oneExactJournalCohort':True,'normalQualifiedCacheHitsAllowed':True,
            'testResultCacheDisabled':True,'defaultVet':True,'CGO_ENABLED':'1',
            'DBFixturesDevice':2064,'compilerAndUpperDevice':31,
            'ROOTLive':ROOT_LIVE,'DEVLive':DEV_LIVE,'DEVAdmission':DEV_INITIAL,
            'sourceCap':SOURCE_CAP,'fixtureCap':FIXTURE_CAP,'evidenceCap':EVIDENCE_CAP,
            'tmpfsCap':SHM_CAP,'combinedMemoryCap':COMBINED_CAP,
            'allOriginalThresholdsPreserved':True,'fitClaim':False}}
    return final_retention(result)

BOOTSTRAP = "import os,sys,stat,hashlib,signal\np=sys.argv[1];n=int(sys.argv[2]);h=sys.argv[3]\nassert sys.flags.isolated==1 and sys.dont_write_bytecode and 0<n<=131072\nassert p=='/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/journal_boundary.py'\ndef ident(s):\n return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]\ndef require(value,message):\n    if not value:\n        raise RuntimeError('journal68 boundary bootstrap: '+message)\n\nLOADER_SIGNALS = (signal.SIGALRM,signal.SIGTERM,signal.SIGINT)\nLOADER_CUSTODY = {'failed':False,'records':[[None,False,None],[None,False,None]]}\n\ndef loader_acquire(name,flags,parent=None):\n    require(not LOADER_CUSTODY['failed'],'no acquisition after loader custody failure')\n    records = LOADER_CUSTODY['records']\n    record = records[0] if records[0][0] is None else records[1]\n    require(record[0] is None,'bounded two-descriptor supervisor loader')\n    record[1] = False\n    record[2] = None\n    try:\n        previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n        try:\n            record[0] = os.open(name,flags,dir_fd=parent)\n            return record[0]\n        finally:\n            signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n    except BaseException:\n        LOADER_CUSTODY['failed'] = True\n        raise\n\ndef loader_cleanup(keep=None):\n    first_error = None\n    for record in reversed(LOADER_CUSTODY['records']):\n        fd = record[0]\n        if fd is None or (keep is not None and fd == keep):\n            continue\n        if record[1]:\n            if first_error is None:\n                first_error = record[2] or RuntimeError('uncertain loader descriptor is not retried')\n            continue\n        try:\n            previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n            try:\n                record[1] = True\n                os.close(fd)\n                record[0] = None\n            finally:\n                signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n        except BaseException as error:\n            LOADER_CUSTODY['failed'] = True\n            if record[2] is None:\n                record[2] = error\n            if first_error is None:\n                first_error = error\n    if first_error is not None:\n        LOADER_CUSTODY['failed'] = True\n        failure = RuntimeError('journal68 boundary bootstrap: descriptor cleanup failed; '\n                               'descriptor/uncertain/error records ' +\n                               repr(LOADER_CUSTODY['records']))\n        failure.gnu_loader_custody = LOADER_CUSTODY\n        raise failure from first_error\n\ntry:\n d=loader_acquire('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)\n for part in p.split('/')[1:-1]:\n  q=loader_acquire(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=d);loader_cleanup(keep=q);d=q\n f=loader_acquire(p.rsplit('/',1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=d)\n try:\n  m=ident(os.fstat(f));assert m[2:7]==[33152,0,0,1,n]\n  a=[];total=0\n  while True:\n   b=os.read(f,min(65536,n+1-total))\n   if not b: break\n   total+=len(b);assert total<=n;a.append(b)\n  raw=b''.join(a)\n  assert len(raw)==n and hashlib.sha256(raw).hexdigest()==h and ident(os.fstat(f))==m\n  assert ident(os.stat(p.rsplit('/',1)[1],dir_fd=d,follow_symlinks=False))==m\n finally: loader_cleanup(keep=d)\nfinally: loader_cleanup()\nassert not LOADER_CUSTODY['failed'] and all(r[0] is None for r in LOADER_CUSTODY['records'])\nsys.argv=[p,*sys.argv[4:]]\nexec(compile(raw,p,'exec'),{'__name__':'__main__','__file__':p})\n"

if __name__=='__main__':
    exit_code=1
    try:
        final=main()
        raw=canonical(final)
        need(len(raw)<=65536,'bounded complete qualified terminal stdout below transport ceiling')
        now()
        sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
        now()
        exit_code=0
    except BaseException as error:
        try:
            final=failure_retention(error)
            raw=canonical(final)
            if len(raw)>262144:
                raw=canonical({'schema':'pinkha-journal68-qualified-controller-stdout-v2',
                    'status':'FAIL_UNQUALIFIED','failure':'bounded failure frame exceeded',
                    'futureNativeGrant':False})
            # A prior resource failure must not be rethrown before its original
            # bounded FAIL frame. The same absolute alarm remains armed.
            sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
        except BaseException:
            pass
    finally:
        cleanup_errors=[]
        if PR is not None and (PR_CLOSE is None or not PR_CLOSE.get('allClosed',False)):
            try:close_prerequisites()
            except BaseException as exc:cleanup_errors.append(type(exc).__name__)
        try:signal.setitimer(signal.ITIMER_REAL,0)
        except BaseException as exc:cleanup_errors.append(type(exc).__name__)
        if B is not None:
            for close_method in (B.close_sockets,B.close_fds):
                try:close_method()
                except BaseException as exc:cleanup_errors.append(type(exc).__name__)
        try:owned_cleanup()
        except BaseException as exc:cleanup_errors.append(type(exc).__name__)
        if (cleanup_errors or CALLER_FAILED or PARENT_CUSTODY['failed'] or
            any(record[0] is not None for record in PARENT_CUSTODY['records'])):exit_code=1
    raise SystemExit(exit_code)
