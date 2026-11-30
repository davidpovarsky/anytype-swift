#!/usr/bin/env python3
"""One Go-dispatched journal test executable; physical DB fixtures, same PID.

Explicit reconstruction from whole retained boundary/Go/GNU definitions.
No inherited lost shim identity is claimed. This shim never compiles, forks,
runs a loader, changes selection or writes to test stdout.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import sys
import time
import types

PREP=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1")
OUTPUT=Path("/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-attempt1")
BUILD=Path("/dev/shm/pinkha-c-journal68-sdk827-component-20261129-attempt1")
SOURCE=Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate")
PACKAGE_DIR=SOURCE/'internal/migrationintent'
FIXTURES=OUTPUT/'fixtures'
SELF=PREP/'journal_test_exec.py'
REQUEST=OUTPUT/'test-entry-request.json'
RECEIPT=OUTPUT/'test-entry-ready.json'
BOUNDARY_PIN={"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/journal_boundary.py","gitBlob":"23a6364d695e4c302086e0298becfa56cdda17ba","bytes":60715,"sha256":"f29c09cb6661857a2a359298cb9f65ee1d9835cd3d1a852d50fe677cad47053e"}
GNU_CORE_PIN={"path":"/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/gnu_inputs.py","gitBlob":"4af4a30eb1f1c915362c42ec07ebd9976f2f43d5","bytes":90030,"sha256":"49d224d2dad61d603648dc200d7e1e1ed123920e1e7ffbc88455a05750f00a05"}
RUN_PATTERN="^(TestStructuralEditorGroupJournalFirstEnvelopeAndColdRead|TestStructuralEditorGroupJournalDurabilityFailureKeepsFirst|TestStructuralEditorGroupJournalImmutableCollisions|TestStructuralEditorGroupJournalOwnTransactionAndCancellation|TestStructuralEditorGroupJournalBindingAndValueRefusals|TestStructuralEditorGroupJournalCanonicalStoredBody|TestStructuralEditorGroupJournalInclusiveLimits|TestStructuralEditorGroupJournalOperationNamespaceAndForeignStore)$"
EXPECTED_FLAGS=['-test.paniconexit0','-test.v=test2json','-test.count=1',
                '-test.parallel=1','-test.timeout=2m0s','-test.run='+RUN_PATTERN]
B=None
CORE=None
DEADLINE=None
SIGNALS={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
FDS=[]
READ_BINARY_BYTES=0
ELF_RANGE_BYTES=0

def need(value,message):
    if not value:
        raise RuntimeError('journal test entry: '+message)

def tick():
    need(DEADLINE is not None and time.monotonic()<DEADLINE,'same finite10-second handoff')
    return None

def interrupted(number,_frame):
    raise RuntimeError('journal test entry interrupted '+str(number))

def ident(st):
    return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,
            st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns]

def canonical(value):
    return (json.dumps(value,sort_keys=True,separators=(',',':'))+'\n').encode()

def parse(raw):
    def unique(pairs):
        result={}
        for key,value in pairs:
            need(key not in result,'duplicate request field')
            result[key]=value
        return result
    return json.loads(raw.decode('utf-8'),object_pairs_hook=unique,
        parse_constant=lambda value: (_ for _ in ()).throw(RuntimeError('nonfinite request')))

def acquired(operation):
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
    try:
        fd=operation()
        FDS.append(fd)
        os.set_inheritable(fd,False)
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def close(fd):
    previous=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
    try:
        if fd in FDS:
            try:
                os.close(fd)
            finally:
                FDS.remove(fd)
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK,previous)

def physical(path,flags):
    path=Path(path)
    need(path.is_absolute() and '..' not in path.parts and '\\' not in str(path),
         'physical absolute fixed path')
    fd=acquired(lambda:os.open('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC))
    try:
        for part in path.parts[1:-1]:
            tick()
            child=acquired(lambda:os.open(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd))
            close(fd);fd=child
        result=acquired(lambda:os.open(path.name,flags|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=fd))
        return result
    finally:
        close(fd)

def metadata(path):
    fd=physical(path,os.O_PATH)
    try:
        return ident(os.fstat(fd))
    finally:
        close(fd)

def read_control(path,pin,maximum):
    tick()
    need(type(pin) is dict and set(pin)>={'path','bytes','sha256'} and pin['path']==str(path)
         and type(pin['bytes']) is int and 0<pin['bytes']<=maximum
         and re.fullmatch('[0-9a-f]{64}',pin['sha256']),'closed whole control pin')
    fd=physical(path,os.O_RDONLY|os.O_NOATIME)
    try:
        before=ident(os.fstat(fd))
        need(before[2:7]==[33152,0,0,1,pin['bytes']],'exact private0600 source/control')
        chunks=[];count=0
        while count<=pin['bytes']:
            tick()
            part=os.read(fd,min(65536,pin['bytes']-count+1))
            if not part:break
            chunks.append(part);count+=len(part)
            need(count<=pin['bytes'],'exact whole control byte ceiling')
        raw=b''.join(chunks)
        need(count==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256']
             and ident(os.fstat(fd))==before==metadata(path),'whole source/full11/name equality')
        if 'gitBlob' in pin:
            need(hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==pin['gitBlob'],
                 'exact immutable source Git identity')
        return raw,{**{k:pin[k] for k in ('path','bytes','sha256')},'metadata':before}
    finally:
        close(fd)

def load_module(raw,path,name):
    module=types.ModuleType(name)
    module.__file__=str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module

def reserve_elf(count):
    tick()
    need(type(count) is int and 0<=count<=65536 and ELF_RANGE_BYTES+count<=8388608,
         'prospective8MiB generated-binary ELF range cap')

def charge_elf(count):
    global ELF_RANGE_BYTES
    ELF_RANGE_BYTES+=count
    need(ELF_RANGE_BYTES<=8388608,'actual generated-binary ELF range cap')

def binary_open(path):
    global READ_BINARY_BYTES
    need(re.fullmatch(re.escape(str(BUILD/'temporary'))+
         r'/go-build[0-9]+/b[0-9]{3}/migrationintent\.test',path),
         'one original Go-generated journal binary under owned RAM work')
    fd=physical(path,os.O_RDONLY|os.O_NOATIME)
    before=ident(os.fstat(fd))
    need(before[0]==31 and stat.S_ISREG(before[2]) and before[3:6]==[0,0,1]
         and before[2]&0o100 and not(before[2]&0o7022) and 0<before[6]<=67108864,
         'bounded owned ordinary executable, no setid/write alias')
    whole=hashlib.sha256();count=0;magic=b''
    while count<=before[6]:
        tick()
        requested=min(65536,before[6]-count+1)
        need(READ_BINARY_BYTES+requested<=67108865,'prospective sole binary plus EOF allowance')
        data=os.read(fd,requested)
        if not data:break
        if not magic:magic=data[:16]
        count+=len(data);READ_BINARY_BYTES+=len(data)
        need(count<=before[6],'exact current test binary ceiling')
        whole.update(data)
    need(count==before[6] and magic.startswith(b'\x7fELF')
         and ident(os.fstat(fd))==before==metadata(path),'whole current binary and full11 stable')
    elf=CORE.elf_metadata(fd,count,tick,charge_elf,reserve_elf)
    need(ident(os.fstat(fd))==before==metadata(path),'same binary after bounded ELF ranges')
    return fd,{'path':path,'bytes':count,'sha256':whole.hexdigest(),'metadata':before},elf

def live_floors(reserve=0):
    tick()
    root=os.statvfs('/')
    dev=os.statvfs('/mnt/development')
    shm=os.statvfs('/dev/shm')
    need(root.f_bavail*root.f_frsize>=1073741824
         and dev.f_bavail*dev.f_frsize>=536870912+reserve
         and shm.f_bavail*shm.f_frsize>=134217728 and shm.f_favail>=4096,
         'unchanged live physical/RAM floors at test entry')
    mem=B.proc_read('/proc/meminfo')
    rows=[x.split() for x in mem.splitlines() if x.startswith('MemAvailable:')]
    need(len(rows)==1 and len(rows[0])==3 and rows[0][1].isdigit() and rows[0][2]=='kB'
         and int(rows[0][1])*1024>=402653184,'unchanged live memory floor')
    return None

def write_receipt(raw,owner):
    need(type(raw) is bytes and len(raw)<=65536,'one bounded test-entry receipt')
    allocation=((len(raw)+4095)//4096)*4096
    live_floors(allocation+65536)
    parent=physical(OUTPUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    fd=None
    try:
        need(ident(os.fstat(parent))[:5]==owner and owner[0]==2064
             and not os.fstatvfs(parent).f_flag&os.ST_RDONLY,
             'same private physical output parent')
        fd=acquired(lambda:os.open(RECEIPT.name,os.O_WRONLY|os.O_CREAT|os.O_EXCL|
             os.O_NOFOLLOW|os.O_CLOEXEC,0o600,dir_fd=parent))
        os.fchmod(fd,0o600)
        offset=0
        while offset<len(raw):
            live_floors(((len(raw)-offset+4095)//4096)*4096+65536)
            count=os.write(fd,raw[offset:offset+65536])
            need(count>0,'positive bounded receipt write');offset+=count
        os.fsync(fd)
        close(fd);fd=None
        os.fsync(parent)
    finally:
        if fd is not None:close(fd)
        close(parent)
    pin={'path':str(RECEIPT),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    actual,current=read_control(RECEIPT,pin,65536)
    need(actual==raw,'whole durable pre-exec receipt')
    live_floors()
    return current

def main():
    global B,CORE,DEADLINE
    need(sys.platform=='linux' and os.uname().machine=='aarch64'
         and sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode
         and os.getuid()==os.geteuid()==0 and os.path.abspath(__file__)==str(SELF),
         'exact isolated current-root test-only shim')
    need(len(sys.argv)==10 and re.fullmatch('[1-9][0-9]{0,5}',sys.argv[1])
         and re.fullmatch('[0-9a-f]{64}',sys.argv[2])
         and sys.argv[4:]==EXPECTED_FLAGS,'one exact generated executable and six unchanged test flags')
    need(os.getcwd()==str(PACKAGE_DIR) and os.execve in os.supports_fd,
         'actual Go package CWD and descriptor exec')
    need(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0)
         and not signal.pthread_sigmask(signal.SIG_BLOCK,[]),'clean Go-dispatched handoff signals')
    DEADLINE=time.monotonic()+10
    previous={s:signal.getsignal(s) for s in SIGNALS}
    for s in SIGNALS:signal.signal(s,interrupted)
    signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
    request_raw,request_pin=read_control(REQUEST,{
        'path':str(REQUEST),'bytes':int(sys.argv[1]),'sha256':sys.argv[2]},65536)
    request=parse(request_raw)
    need(type(request) is dict and set(request)=={
        'schema','shimSource','boundarySource','gnuCoreSource','parentProcess',
        'compilerEnvironment','ownedDirectories','selection','permittedRuntime','gnuObservation'},
        'closed independent test-entry request')
    need(request['schema']=='pinkha-journal68-test-entry-request-v2'
         and request['boundarySource']=={k:BOUNDARY_PIN[k] for k in ('path','bytes','sha256')}
         and request['gnuCoreSource']=={k:GNU_CORE_PIN[k] for k in ('path','bytes','sha256')},
         'exact current boundary/GNU parser source binding')
    own_raw,own_pin=read_control(SELF,request['shimSource'],131072)
    boundary_raw,boundary_pin=read_control(BOUNDARY_PIN['path'],BOUNDARY_PIN,131072)
    core_raw,core_pin=read_control(GNU_CORE_PIN['path'],GNU_CORE_PIN,131072)
    B=load_module(boundary_raw,BOUNDARY_PIN['path'],'journal_test_boundary_definitions')
    B.DEADLINE=DEADLINE
    CORE=load_module(core_raw,GNU_CORE_PIN['path'],'journal_test_exact_generated_elf_parser')
    need(B.self_fds()==sorted([0,1,2,*FDS,*B.FDS]),'no unexpected inherited file descriptors')
    std=[]
    for n in (0,1,2):
        target=os.readlink('/proc/self/fd/'+str(n))
        mode=os.fstat(n).st_mode
        need((n==0 and target=='/dev/null' and stat.S_ISCHR(mode))
             or (n in (1,2) and re.fullmatch(r'pipe:\[[0-9]+\]',target) and stat.S_ISFIFO(mode)),
             'original Go test pipe descriptors only')
        std.append({'fd':n,'target':target})
    # READY is not known before the original Go boundary writes it. Read it
    # through the exact fixed path with a finite whole current body below.
    rfd=physical(OUTPUT/'boundary-ready.json',os.O_RDONLY|os.O_NOATIME)
    try:
        rm=ident(os.fstat(rfd));need(rm[2:6]==[33152,0,0,1] and 0<rm[6]<=131072,'bounded actual READY')
        data=[];count=0
        while count<=rm[6]:
            tick();part=os.read(rfd,min(65536,rm[6]-count+1))
            if not part:break
            count+=len(part);need(count<=rm[6],'whole READY ceiling');data.append(part)
        ready_raw=b''.join(data)
        need(len(ready_raw)==rm[6] and ident(os.fstat(rfd))==rm==
             metadata(OUTPUT/'boundary-ready.json'),'whole READY full11')
    finally:close(rfd)
    ready_pin={'path':str(OUTPUT/'boundary-ready.json'),'bytes':len(ready_raw),
               'sha256':hashlib.sha256(ready_raw).hexdigest(),'metadata':rm}
    ready=parse(ready_raw)
    need(ready['schema']=='pinkha-journal68-no-egress-ready-v1'
         and ready['status']=='READY_NO_EGRESS_READONLY_INPUTS_BEFORE_GO_EXEC_NOT_TEST_ACCEPTANCE'
         and ready['testEntryRequest']=={k:request_pin[k] for k in ('path','bytes','sha256')}
         and ready['testShim']==request['shimSource']
         and ready['parentProcess']==request['parentProcess']
         and ready['selection']==request['selection']
         and ready['gnuObservation']==request['gnuObservation'],
         'actual original boundary request, owner, source and selection')
    me=B.process_identity(os.getpid())
    leader=B.process_identity(os.getpgrp())
    need(leader==ready['owner'] and me['ppid']==leader['pid']
         and me['pgid']==me['sid']==leader['pid'] and me['pid']!=leader['pid']
         and B.namespace_ids()==ready['afterNamespaces'],
         'actual direct Go child in the still-owned original session/namespaces')
    status=B.status_fields()
    need(all(int(status[k],16)==0 for k in ('CapInh','CapPrm','CapEff','CapBnd','CapAmb'))
         and status['NoNewPrivs']=='1' and status['Seccomp']=='2'
         and status['Seccomp_filters']==ready['restrictedStatus']['Seccomp_filters'],
         'same inherited no-capability/no-egress policy')
    env=dict(request['compilerEnvironment'])
    need(all(env.get(k)==v for k,v in B.REQUIRED_ENV.items())
         and set(env)<=set(B.REQUIRED_ENV)|{'HOME'},'exact compiler environment')
    env['PATH']=env['GOROOT']+'/bin:'+env['PATH']
    env['PWD']=str(PACKAGE_DIR)
    need(dict(os.environ)==env and ready['environmentSHA256']==hashlib.sha256(
         json.dumps(request['compilerEnvironment'],sort_keys=True,separators=(',',':')).encode()).hexdigest(),
         'exact installed Go AppendPATH and absolute AppendPWD transformations')
    fixtures=physical(FIXTURES,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    output=physical(OUTPUT,os.O_RDONLY|os.O_DIRECTORY|os.O_NOATIME)
    try:
        need(ident(os.fstat(fixtures))[:5]==request['ownedDirectories'][str(FIXTURES)]
             and ident(os.fstat(output))[:5]==request['ownedDirectories'][str(OUTPUT)]
             and os.fstat(fixtures).st_dev==2064
             and stat.S_IMODE(os.fstat(fixtures).st_mode)==0o700
             and not os.fstatvfs(fixtures).f_flag&os.ST_RDONLY,
             'actual private physicalDEV fixtures, never RAM database substitution')
    finally:
        close(fixtures);close(output)
    live_floors()
    binary_fd,binary,elf=binary_open(sys.argv[3])
    runtime=request['permittedRuntime']
    need(type(runtime) is dict and set(runtime)=={'gnuObservation','interpreterPaths','neededNames'}
         and runtime['gnuObservation']==request['gnuObservation']
         and type(runtime['interpreterPaths']) is list and 0<len(runtime['interpreterPaths'])<=8
         and type(runtime['neededNames']) is list and len(runtime['neededNames'])<=128,
         'closed actual GNU-derived runtime names')
    need(elf['interpreter'] is None or elf['interpreter'] in runtime['interpreterPaths'],
         'actual binary interpreter is previously GNU-qualified')
    need(set(elf['neededNames'])<=set(runtime['neededNames'])
         and not elf['declaredDynamicStrings'].get('rpath')
         and not elf['declaredDynamicStrings'].get('runpath'),
         'no new loader-name/search-path authority from generated binary')
    after_env=dict(env);after_env['TMPDIR']=str(FIXTURES)
    need({k for k in env if env[k]!=after_env[k]}=={'TMPDIR'},'change only the DB fixture directory')
    record={'schema':'pinkha-journal68-test-entry-ready-v2',
        'status':'PRE_EXEC_ONLY_REQUIRES_ORIGINAL68_EVENTS_AND_NORMAL_GROUP_CLOSURE',
        'request':request_pin,'shimSource':own_pin,'boundarySource':boundary_pin,
        'gnuCoreSource':core_pin,'boundaryReady':ready_pin,
        'process':me,'originalGoLeader':leader,'namespaces':ready['afterNamespaces'],
        'restrictedStatus':status,'standardDescriptors':std,
        'binary':binary,'binaryELF':elf,'actualTestArgv':sys.argv[3:],
        'environmentBefore':env,'environmentAfter':after_env,
        'permittedRuntime':runtime,'fixturePath':str(FIXTURES),'fixtureDevice':2064,
        'fixtureOwner':request['ownedDirectories'][str(FIXTURES)],
        'selection':request['selection'],'binaryPayloadBytesRead':READ_BINARY_BYTES,
        'additionalGeneratedELFRangeBytesRead':ELF_RANGE_BYTES,
        'children':0,'samePIDExecOnly':True,'execCountAtReceipt':0,
        'testOrRuntimeAcceptance':False}
    written=write_receipt(canonical(record),request['ownedDirectories'][str(OUTPUT)])
    need(B.process_identity(os.getpid())==me and B.process_identity(leader['pid'])==leader
         and B.namespace_ids()==ready['afterNamespaces'] and B.status_fields()==status
         and ident(os.fstat(binary_fd))==binary['metadata']==metadata(binary['path']),
         'same actual current process/binary/policy after durable receipt')
    for fd in list(FDS):
        if fd!=binary_fd:close(fd)
    B.close_fds()
    need(B.self_fds()==sorted([0,1,2,binary_fd]) and not os.get_inheritable(binary_fd),
         'only one owned CLOEXEC executable descriptor survives')
    live_floors()
    tick()
    signal.setitimer(signal.ITIMER_REAL,0)
    for s,handler in previous.items():signal.signal(s,handler)
    os.execve(binary_fd,sys.argv[3:],after_env)

if __name__=='__main__':
    try:
        main()
    except BaseException as error:
        try:
            os.write(2,('JOURNAL68_TEST_ENTRY_REFUSED '+type(error).__name__+': '+str(error))[:2048].encode()+b'\n')
        finally:
            raise SystemExit(79)
    finally:
        signal.setitimer(signal.ITIMER_REAL,0)
        if B is not None:
            B.close_fds()
        for fd in list(FDS):
            close(fd)
