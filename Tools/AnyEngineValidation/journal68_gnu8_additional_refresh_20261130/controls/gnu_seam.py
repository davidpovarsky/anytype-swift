#!/usr/bin/env python3
"""One original f9-owned GNU metadata/dependency observation; no compiler/test.

Only exact new preparation/evidence files are used. Written candidates remain
provisional until the original successful job and final stdout are joined.
"""
import base64
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import resource
import signal
import stat
import struct
import sys
import time
import types
import zlib

START = time.monotonic()
DEADLINE, WORK_END = START+75, START+60
PREP = Path('/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8')
OUTPUT = Path('/var/lib/pinkha-c-journal68-gnu-seam-20261129-attempt8')
SELF = PREP/'gnu_seam.py'
BOUNDARY = PREP/'gnu_boundary_probe.py'
CORE = PREP/'gnu_inputs.py'
PACKET = PREP/'gnu-packet.json'
RETAINED = PREP/'gnu-retained-attempt3.json'
TRANSITION = PREP/'gnu-current-transition.json'
REQUEST = OUTPUT/'request.json'
TEMPORARY = OUTPUT/'temporary'
CANDIDATE = OUTPUT/'terminal-candidate.json'
COMMAND = OUTPUT/'commands'/'gnu-metadata'
EXPECTED_PARENT = ['2049','83657','16877','0','0']
CORE_PIN = {"gitBlob":"2e6fd638bada995921c0080c341b0800863cfb99","bytes":148730,"sha256":"0ee4b11ff0973504ddb6fd320eeb40cec1532d6d5105f78a2693ae82f1db0a45"}
RETAINED_PIN = {"gitBlob":"56eca29b0cacbbfb490ca477eaa597439211d696","bytes":205280,"sha256":"baf551078c91df350acc807e89dbc641334725c8976fee33b81106213731c263"}
TRANSITION_PIN = {"gitBlob":"4d10ca447cd11da9a78801a406de9db1c8621ac8","bytes":152191,"sha256":"059d91ff44566a29512915bb4305905475a544d4bbda8a033424b8626bad062e"}
PACKET_PIN = {'bytes':152926,'sha256':'263075f5f9cadeda041751ed0e7253f87f3d818f12149feeb81e7195566d88b1',
              'gitBlob':'3ae427536cdb2de7d72bde27047cfb2973c958e3'}
F9_PIN = {'bytes':9527,'sha256':'f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56',
          'gitBlob':'e2155f395e5839ba0f8ed41e1057b9a228415f2c'}
MEMBERSHIP = {'gitBlob':'c1aa4a14d666aea94b1cb6119f7131d749e616f1','bytes':4090,
              'sha256':'0ab60ffcfa37943de929f6ee34a598cc5c9fc75285b7270f031cfed802efe7da',
              'combinedPackages':367,'cgoPackages':['net','runtime/cgo'],
              'rootQualification':'b81499d14fd389fcda1e6cd3d70734ab4da6822e'}
SIGNALS = {signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
b = None
_owned = {}
_ledger = []
_created = []
_observed_group = {}
_samples = []
_input_ledger = None
_retained = None
_controls = []
_final_pins = []
_output_created = False
_setup_prep_allocation = 0
_group_absence_latched = False

def require(value,message):
    if not value:
        raise RuntimeError('GNU owner: '+message)

def tick():
    require(time.monotonic() < DEADLINE,'unchanged75-second controller bound')

def interrupted(number,_frame):
    raise RuntimeError('GNU owner interrupted by signal '+str(number))

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),
                      ensure_ascii=True,allow_nan=False).encode('ascii')

def full11(st):
    return [str(st.st_dev),str(st.st_ino),str(st.st_mode),str(st.st_uid),str(st.st_gid),
            str(st.st_nlink),str(st.st_size),str(st.st_blocks),
            str(st.st_atime_ns),str(st.st_mtime_ns),str(st.st_ctime_ns)]

def opened(path,flags,mode=0o600):
    path = Path(path)
    require(path.is_absolute() and '..' not in path.parts and '\\' not in str(path),
            'fixed absolute physical path')
    state = getattr(opened, '_custody', None)
    if state is None:
        state = {'failed':False, 'records':None}
        opened._custody = state
    require(not state['failed'], 'no new path walk after uncertain descriptor cleanup')
    # Two records suffice for the original incremental parent/next walk.
    # Allocate/register both records before any open; a failed close is never retried.
    records = [[None,False,False,None], [None,False,False,None]]
    state['records'] = records

    def acquire(name, open_flags, parent=None, leaf=False):
        entry = records[0] if records[0][0] is None else records[1]
        require(entry[0] is None, 'bounded two-descriptor path walk')
        entry[1] = False
        entry[2] = False
        entry[3] = None
        previous = signal.pthread_sigmask(
            signal.SIG_BLOCK, (signal.SIGALRM,signal.SIGTERM,signal.SIGINT))
        try:
            if leaf:
                entry[0] = os.open(name,open_flags,mode,dir_fd=parent)
            else:
                entry[0] = os.open(name,open_flags,dir_fd=parent)
            return entry[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)

    def cleanup(keep=None):
        first_error = None
        for entry in reversed(records):
            fd = entry[0]
            if fd is None or (keep is not None and fd == keep):
                continue
            if entry[1]:
                if first_error is None:
                    first_error = entry[3] or RuntimeError('uncertain descriptor is not retried')
                continue
            try:
                previous = signal.pthread_sigmask(
                    signal.SIG_BLOCK, (signal.SIGALRM,signal.SIGTERM,signal.SIGINT))
                try:
                    entry[1] = True
                    os.close(fd)
                    entry[0] = None
                    entry[2] = False
                finally:
                    signal.pthread_sigmask(signal.SIG_SETMASK,previous)
            except BaseException as error:
                state['failed'] = True
                if entry[3] is None:
                    entry[3] = error
                if first_error is None:
                    first_error = error
        if first_error is not None:
            state['failed'] = True
            failure = RuntimeError('GNU owner: path descriptor cleanup failed; '
                                   'descriptor/uncertain/transferred/error records ' + repr(records))
            failure.gnu_parent_opened_custody = state
            raise failure from first_error

    try:
        fd = acquire('/',os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
        if str(path) == '/':
            result = fd
        else:
            for name in path.parts[1:-1]:
                tick()
                nxt = acquire(name,os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                              parent=fd)
                cleanup(keep=nxt)
                fd = nxt
            result = acquire(path.name,flags | os.O_NOFOLLOW | os.O_CLOEXEC,
                             parent=fd,leaf=True)
        cleanup(keep=result)
        for entry in records:
            if entry[0] == result:
                entry[2] = True
                return result
        raise RuntimeError('GNU owner: returned path descriptor has no custody record')
    except BaseException:
        # Until a successful return, the leaf remains owned even if a parent close fails.
        cleanup()
        raise

def source_read(path,count,sha,limit=2097152):
    require(type(count) is int and 0 < count <= limit and
            re.fullmatch('[0-9a-f]{64}',sha) is not None,'complete bounded source pin')
    fd = opened(path,os.O_RDONLY | os.O_NOATIME)
    try:
        st = os.fstat(fd)
        expected = full11(st)
        require(stat.S_ISREG(st.st_mode) and st.st_nlink == 1 and st.st_uid == st.st_gid == 0
                and stat.S_IMODE(st.st_mode) == 0o600 and st.st_size == count,
                'private exact-size source/control')
        raw = bytearray()
        while len(raw) <= count:
            tick()
            part = os.read(fd,min(65536,count-len(raw)+1))
            if not part:
                break
            raw.extend(part)
        require(len(raw) == count and hashlib.sha256(raw).hexdigest() == sha and
                full11(os.fstat(fd)) == expected,'whole NOATIME bytes and complete identity')
        named = opened(path,os.O_PATH)
        try:
            require(full11(os.fstat(named)) == expected,'same complete named file')
        finally:
            os.close(named)
        return bytes(raw),{'path':str(path),'bytes':count,'sha256':sha,'metadata11':expected}
    finally:
        os.close(fd)

def source_audit(pin):
    raw,current = source_read(pin['path'],pin['bytes'],pin['sha256'],8388608)
    require(current == pin,'full source/control metadata and bytes unchanged')
    return raw

def public_meta(path,directory=False):
    fd = opened(path,os.O_PATH | (os.O_DIRECTORY if directory else 0))
    try:
        return full11(os.fstat(fd))
    finally:
        os.close(fd)

def private_owner(path,wanted=None):
    meta = public_meta(path,True)
    require(meta[0] == '2049' and meta[2:5] == ['16832','0','0'] and
            (wanted is None or meta[:5] == wanted),'same private owned directory')
    return meta[:5]

def names(path):
    fd = opened(path,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
    try:
        before = full11(os.fstat(fd))
        result = []
        with os.scandir(fd) as iterator:
            for item in iterator:
                tick()
                require(len(result) < 128,'incremental owned membership bound')
                result.append(item.name)
        require(full11(os.fstat(fd)) == before,'NOATIME directory metadata unchanged')
        return sorted(result)
    finally:
        os.close(fd)

def initial_resources():
    tick()
    root,dev = os.statvfs('/'),os.statvfs('/mnt/development')
    values = {'rootFreeBytes':root.f_bavail*root.f_frsize,
              'developmentFreeBytes':dev.f_bavail*dev.f_frsize}
    fd = os.open('/proc/meminfo',os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC)
    try:
        raw = os.read(fd,32769)
        require(len(raw) <= 32768,'bounded initial MemAvailable source')
    finally:
        os.close(fd)
    rows = [line.split() for line in raw.decode('ascii').splitlines()
            if line.startswith('MemAvailable:')]
    require(len(rows) == 1 and len(rows[0]) == 3 and rows[0][2] == 'kB',
            'one actual available-memory value')
    values['memAvailableBytes'] = int(rows[0][1])*1024
    require(values['rootFreeBytes'] >= 1090519040 and
            values['developmentFreeBytes'] >= 536870912 and
            values['memAvailableBytes'] >= 1073741824,
            'unchanged distinct metadata admission floors and16MiB reserve')
    return values

def group_sample():
    global _group_absence_latched
    if not _ledger or _ledger[-1].get('pid') is None:
        return {'groupPID':None,'members':[],'rssBytes':0,'notLaunched':True}
    row = _ledger[-1]
    if row.get('processGroupAbsent'):
        _group_absence_latched = True
    if _group_absence_latched:
        return {'groupPID':row['pid'],'members':[],'rssBytes':0,'positiveAbsenceLatched':True}
    pgid = row['pid']
    result,total,count = [],0,0
    with os.scandir('/proc') as iterator:
        for item in iterator:
            tick()
            if not item.name.isdecimal():
                continue
            count += 1
            require(count <= 8192,'bounded live owned-group stat census')
            pid = int(item.name)
            try:
                raw = b.proc_read('/proc/%d/stat'%pid)
            except (FileNotFoundError,ProcessLookupError):
                continue
            end = raw.rfind(') ')
            require(end > 0,'bounded process stat syntax')
            fields = raw[end+2:].split()
            require(len(fields) >= 22,'full stat fields for ownership/RSS')
            if int(fields[2]) != pgid:
                continue
            identity = {'pid':pid,'ppid':int(fields[1]),'pgid':int(fields[2]),
                        'sid':int(fields[3]),'startTicks':int(fields[19])}
            require(identity['sid'] == pgid and identity['startTicks'] > 0 and
                    len(result) < 128,'positive current f9 group/session identity')
            rss = int(fields[21])*os.sysconf('SC_PAGE_SIZE')
            require(rss >= 0,'nonnegative sampled RSS')
            result.append({**identity,'rssBytes':rss})
            total += rss
            key = str(pid)+':'+str(identity['startTicks'])
            require(key in _observed_group or len(_observed_group) < 256,
                    'bounded observed owned identities')
            _observed_group[key] = identity
    require(total <= 536870912,'sampled whole owned GNU group RSS <=512MiB')
    return {'groupPID':pgid,'members':result,'rssBytes':total,'sampledNotInstantaneous':True}

def check_resources(initial=False,reserve=0,with_group=True):
    tick()
    require(type(reserve) is int and 0 <= reserve <= 8388608,'bounded prospective write reserve')
    if b is not None and _output_created:
        b.resource_check(True,reserve)
        snapshot = dict(b._resources[-1])
    else:
        root,dev = os.statvfs('/'),os.statvfs('/mnt/development')
        snapshot = {'rootFreeBytes':root.f_bavail*root.f_frsize,
                    'developmentFreeBytes':dev.f_bavail*dev.f_frsize,
                    'chargedBytes':_setup_prep_allocation}
        require(snapshot['rootFreeBytes'] >= 1073741824+reserve and
                snapshot['developmentFreeBytes'] >= 536870912 and
                _setup_prep_allocation+reserve <= 16777216,
                'live floors and initial finite preparation allocation')
        if b is not None:
            rss_fields = [line.split() for line in b.proc_read('/proc/self/status').splitlines()
                          if line.startswith('VmRSS:')]
            require(len(rss_fields) == 1 and rss_fields[0][2] == 'kB' and
                    int(rss_fields[0][1])*1024 <= 268435456,'sampled parent RSS <=256MiB')
    if initial:
        snapshot['admission'] = initial_resources()
    if with_group:
        snapshot['group'] = group_sample()
    require(len(_samples) < 2048,'bounded parent resource samples')
    _samples.append({'seconds':time.monotonic()-START,**snapshot})
    return None

def input_checkpoint():
    tick()
    if not _samples or time.monotonic()-START-_samples[-1]['seconds'] >= .1:
        check_resources(with_group=False)
    return None

def create_directory(path):
    require(path in (OUTPUT,TEMPORARY),'two explicit parent-created directories')
    check_resources(reserve=65536,with_group=False)
    parentfd = opened(path.parent,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
    try:
        expected = EXPECTED_PARENT if path == OUTPUT else _owned[str(OUTPUT)]
        require(full11(os.fstat(parentfd))[:5] == expected,'actual exclusive directory parent')
        os.mkdir(path.name,0o700,dir_fd=parentfd)
        _created.append(str(path))
        os.fsync(parentfd)
    finally:
        os.close(parentfd)
    return private_owner(path)

def write_owned(path,raw):
    allowed = {REQUEST,CANDIDATE,COMMAND/'started.json',COMMAND/'result.json'}
    require(path in allowed and type(raw) is bytes and len(raw) <= 4194304,
            'one exact bounded parent/f9 evidence path')
    reserve = ((len(raw)+4095)//4096)*4096+65536
    check_resources(reserve=reserve)
    parentfd = opened(path.parent,os.O_RDONLY | os.O_DIRECTORY | os.O_NOATIME)
    fd = None
    try:
        private_owner(path.parent)
        fd = os.open(path.name,os.O_WRONLY | os.O_CREAT | os.O_EXCL |
                     os.O_NOFOLLOW | os.O_CLOEXEC,0o600,dir_fd=parentfd)
        _created.append(str(path))
        at = 0
        while at < len(raw):
            tick()
            count = os.write(fd,raw[at:at+65536])
            require(count > 0,'complete exclusive parent write')
            at += count
        os.fsync(fd)
        os.fsync(parentfd)
        before = full11(os.fstat(fd))
    finally:
        if fd is not None:
            os.close(fd)
        os.close(parentfd)
    readback,pin = source_read(path,len(raw),hashlib.sha256(raw).hexdigest(),4194304)
    require(readback == raw and pin['metadata11'] == before,'whole original persisted bytes/full11')
    check_resources()
    _final_pins.append(pin)
    return pin

def f9_save(path,value):
    return write_owned(Path(path),canonical(value)+b'\n')

def digest(path):
    path = Path(path)
    require(path == COMMAND/'original.log','sole f9 original log digest')
    fd = opened(path,os.O_RDONLY | os.O_NOATIME)
    try:
        s = os.fstat(fd)
        before = full11(s)
        require(stat.S_ISREG(s.st_mode) and s.st_uid == s.st_gid == 0 and s.st_nlink == 1
                and stat.S_IMODE(s.st_mode) == 0o600 and 0 <= s.st_size <= 131072,
                'bounded original supervisor log')
        raw = bytearray()
        while len(raw) <= s.st_size:
            tick()
            part = os.read(fd,min(65536,s.st_size-len(raw)+1))
            if not part:
                break
            raw.extend(part)
        require(len(raw) == s.st_size and full11(os.fstat(fd)) == before and
                public_meta(path) == before,'complete unchanged original log')
        return hashlib.sha256(raw).hexdigest()
    finally:
        os.close(fd)

def observe():
    try:
        check_resources()
        if time.monotonic() >= WORK_END:
            return 'unchanged60-second outer work interval exhausted'
        return None
    except BaseException as exc:
        return type(exc).__name__+': '+str(exc)[:1024]

BOUNDARY_PIN = {"gitBlob":"4fb576b932c0153a056e9f9968739a598287f7a8","bytes":91083,"sha256":"3a953e3794b149ad56b39cc25b96757090f7d582aa5ee55e4572965e7438e30f"}
F9_SOURCE = "\"\"\"Bounded Linux command ownership for the two isolated Swift successors.\n\nThe leader remains an unreaped child until all other members of its newly\ncreated process group have gone. Its PID therefore cannot be recycled while a\nresidual compiler group is being signalled. Positive group absence is latched;\nthat historical numeric ID is never probed or signalled again.\n\"\"\"\nimport os\nimport signal\nimport subprocess\nimport time\nfrom pathlib import Path\n\nSTOP_SIGNALS = {signal.SIGTERM, signal.SIGINT}\n\n\ndef install_interrupt_handlers():\n    def interrupted(number, _frame):\n        raise RuntimeError('owned Swift controller interrupted by signal '+str(number))\n    for number in STOP_SIGNALS:\n        signal.signal(number, interrupted)\n    signal.pthread_sigmask(signal.SIG_UNBLOCK, STOP_SIGNALS)\n\n\ndef ignore_interrupts():\n    previous = {number:signal.getsignal(number) for number in STOP_SIGNALS}\n    for number in STOP_SIGNALS:\n        signal.signal(number, signal.SIG_IGN)\n    return previous\n\n\ndef child_signals():\n    for number in STOP_SIGNALS:\n        signal.signal(number, signal.SIG_DFL)\n    signal.pthread_sigmask(signal.SIG_UNBLOCK, STOP_SIGNALS)\n\n\ndef other_group_members(pgid):\n    \"\"\"Bounded PID/session census; never retain command lines or process names.\"\"\"\n    members = []\n    began = time.monotonic()\n    count = 0\n    for directory in Path('/proc').iterdir():\n        if not directory.name.isdecimal() or int(directory.name) == pgid:\n            continue\n        count += 1\n        if count > 200000 or time.monotonic()-began > 5:\n            raise RuntimeError('bounded owned process-group census exceeded')\n        try:\n            with (directory/'stat').open('rb') as stream:\n                raw = stream.read(8193)\n        except (FileNotFoundError, ProcessLookupError):\n            continue\n        if len(raw) > 8192:\n            raise RuntimeError('bounded process identity record exceeded')\n        closing = raw.rfind(b') ')\n        if closing < 0:\n            raise RuntimeError('malformed process identity record')\n        fields = raw[closing+2:].split()\n        if len(fields) < 20:\n            raise RuntimeError('short process identity record')\n        if int(fields[2]) == pgid:\n            if int(fields[3]) != pgid:\n                raise RuntimeError('owned group session identity changed')\n            members.append(int(directory.name))\n    return members\n\n\ndef run(folder, argv, cwd, env, timeout, observe, save, digest, ledger, statistics=None):\n    \"\"\"observe returns a stop reason or None; all original gates stay callers'.\"\"\"\n    folder = Path(folder)\n    folder.mkdir(parents=True, exist_ok=False)\n    started = time.monotonic()\n    row = {'argv':argv, 'cwd':str(cwd), 'exitCode':None, 'stopReason':None,\n           'processGroupAbsent':False, 'forcedCleanup':False, 'signals':[],\n           'cleanupErrors':[], 'unreapedLeaderDuringGroupCleanup':True}\n    ledger.append(row)\n    process = None\n    original_error = None\n    absent = False\n    reaped = False\n    clean_handlers = None\n\n    def remember(error):\n        nonlocal original_error\n        if original_error is None:\n            original_error = error\n            row['originalError'] = {'type':type(error).__name__, 'message':str(error)}\n\n    def leader_exit():\n        if process is None or reaped:\n            raise RuntimeError('leader identity no longer eligible for group cleanup')\n        return os.waitid(os.P_PID, process.pid, os.WEXITED|os.WNOHANG|os.WNOWAIT)\n\n    def group_absent():\n        nonlocal absent\n        if absent:\n            return True\n        try:\n            os.killpg(process.pid, 0)\n        except ProcessLookupError:\n            absent = True\n            row['absenceObservedAtSeconds'] = time.monotonic()-started\n        return absent\n\n    def send_owned(number):\n        if absent:\n            return\n        if reaped:\n            raise RuntimeError('refuse signalling after leader was reaped')\n        # waitid also proves this is still our unreaped child, even if it has\n        # exited. A PID belonging to another process can never satisfy it.\n        leader_exit()\n        if group_absent():\n            return\n        if os.getpgid(process.pid) != process.pid or os.getsid(process.pid) != process.pid:\n            raise RuntimeError('owned leader group/session changed')\n        try:\n            os.killpg(process.pid, number)\n            row['signals'].append(int(number))\n        except ProcessLookupError:\n            group_absent()\n\n    def drain_unreaped(seconds):\n        deadline = time.monotonic()+seconds\n        while True:\n            exited = leader_exit()\n            members = other_group_members(process.pid)\n            if exited is not None and not members:\n                return True\n            if time.monotonic() >= deadline:\n                row['unresolvedOtherGroupMembers'] = members\n                return False\n            time.sleep(.05)\n\n    try:\n        reason = observe()\n        if reason is not None:\n            row['stopReason'] = reason\n            raise RuntimeError(reason)\n        with (folder/'original.log').open('xb') as output:\n            # Do not let an asynchronous controller signal land between a\n            # successful fork and retaining its Popen handle. The child resets\n            # and unblocks these signals before exec, including inherited masks.\n            previous_mask = signal.pthread_sigmask(signal.SIG_BLOCK, STOP_SIGNALS)\n            try:\n                process = subprocess.Popen(argv, cwd=cwd, env=env,\n                    stdin=subprocess.DEVNULL, stdout=output, stderr=subprocess.STDOUT,\n                    start_new_session=True, preexec_fn=child_signals)\n                row.update(pid=process.pid, pgid=process.pid)\n            finally:\n                signal.pthread_sigmask(signal.SIG_SETMASK, previous_mask)\n            save(folder/'started.json', {'pid':process.pid, 'argv':argv, 'cwd':str(cwd), 'at':time.time()})\n            while True:\n                reason = observe()\n                if reason is None and time.monotonic()-started > timeout:\n                    reason = 'timeout'\n                if reason is not None:\n                    row['stopReason'] = reason\n                    raise RuntimeError(reason)\n                if leader_exit() is not None:\n                    members = other_group_members(process.pid)\n                    if members:\n                        row['residualMembersAfterLeaderExit'] = members\n                        raise RuntimeError('owned descendants outlived command leader')\n                    break\n                time.sleep(.2)\n    except BaseException as error:\n        remember(error)\n    finally:\n        clean_handlers = ignore_interrupts()\n        if process is not None:\n            try:\n                if original_error is not None or leader_exit() is None or other_group_members(process.pid):\n                    row['forcedCleanup'] = True\n                    send_owned(signal.SIGTERM)\n                    if not drain_unreaped(5):\n                        send_owned(signal.SIGKILL)\n                        if not drain_unreaped(5):\n                            raise RuntimeError('owned command group remained unresolved after bounded cleanup')\n                # Only now may the leader PID be reused. Never signal it again,\n                # whether the following positive absence succeeds or fails.\n                row['exitCode'] = process.wait(timeout=2)\n                reaped = True\n                row['processGroupAbsent'] = group_absent()\n                if not row['processGroupAbsent']:\n                    raise RuntimeError('owned group absence was not positively proved')\n            except BaseException as error:\n                row['cleanupErrors'].append({'type':type(error).__name__, 'message':str(error)})\n                remember(error)\n                if not reaped and not absent:\n                    try:\n                        send_owned(signal.SIGKILL)\n                        if not drain_unreaped(5):\n                            raise RuntimeError('final owned cleanup remained unresolved')\n                        row['exitCode'] = process.wait(timeout=2)\n                        reaped = True\n                        row['processGroupAbsent'] = group_absent()\n                    except BaseException as final_error:\n                        row['cleanupErrors'].append({'type':type(final_error).__name__, 'message':str(final_error)})\n        row['seconds'] = time.monotonic()-started\n        try:\n            reason = observe()\n            if reason is not None:\n                if row['stopReason'] is None:\n                    row['stopReason'] = reason\n                remember(RuntimeError(reason))\n            if statistics is not None:\n                row.update(statistics)\n            if (folder/'original.log').is_file():\n                row['logSHA256'] = digest(folder/'original.log')\n            save(folder/'result.json', row)\n        except BaseException as error:\n            row['retentionError'] = {'type':type(error).__name__, 'message':str(error)}\n            remember(error)\n        if original_error is None:\n            for number, handler in clean_handlers.items():\n                signal.signal(number, handler)\n    if original_error is not None:\n        raise original_error\n    if row['exitCode'] != 0 or not row['processGroupAbsent'] or row['forcedCleanup']:\n        raise RuntimeError('owned command did not finish normally: '+folder.name)\n    return folder/'original.log', row\n"

def load_source(raw,path,name):
    module = types.ModuleType(name)
    module.__file__ = str(path)
    exec(compile(raw,str(path),'exec'),module.__dict__)
    return module

def git_hash(raw):
    return hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def declared_environment():
    forbidden = {'CPATH','C_INCLUDE_PATH','CPLUS_INCLUDE_PATH','OBJC_INCLUDE_PATH',
        'COMPILER_PATH','LIBRARY_PATH','DEPENDENCIES_OUTPUT','SUNPRO_DEPENDENCIES',
        'GCC_EXEC_PREFIX','GCC_COMPARE_DEBUG','GCC_COLORS','SOURCE_DATE_EPOCH','GLIBC_TUNABLES',
        'CGO_CFLAGS','CGO_CPPFLAGS','CGO_CXXFLAGS','CGO_FFLAGS','CGO_LDFLAGS','GOCACHEPROG'}
    require(not any(k in forbidden or k.startswith(('LD_','DYLD_','GCC_'))
                    for k in os.environ),'no inherited compiler/loader override')
    env = {'PATH':'/usr/bin:/bin','LC_ALL':'C','LANG':'C','TZ':'UTC',
           'CC':'/usr/bin/aarch64-linux-gnu-gcc-13','TMPDIR':str(TEMPORARY)}
    if 'HOME' in os.environ:
        env['HOME'] = os.environ['HOME']
    require(all(type(x) is str and len(x) <= 8192 and '\x00' not in x for x in env.values()),
            'bounded original HOME and exact task environment')
    return env

def current_sources_audit():
    for pin in _controls:
        source_audit(pin)
    if _input_ledger is not None:
        _input_ledger.audit()
    require(names(PREP) == ['gnu-current-transition.json','gnu-packet.json','gnu-retained-attempt3.json','gnu_boundary_probe.py','gnu_inputs.py','gnu_seam.py'],
            'same closed preparation membership')
    private_owner(PREP,_owned[str(PREP)])
    if _output_created:
        private_owner(OUTPUT,_owned[str(OUTPUT)])
        private_owner(TEMPORARY,_owned[str(TEMPORARY)])
        require(names(TEMPORARY) == [],'GNU temporary directory remains empty')

def audit_observed_inputs(ledger,core,packet):
    require(type(ledger) is dict and ledger['schema'] == 'pinkha-journal68-gnu-finite-public-inputs-v6'
            and ledger['unadmittedLeaves'] == [] and
            ledger['limits'] == core.LIMITS and
            ledger['futureBuildInputQualification'] is False and
            ledger['retainedPayloadAndELFRangeBytesRead'] == core.RETAINED_INPUT_BYTES and
            ledger['retainedPrefixQualification'] == _retained['summary'] and
            ledger['currentTransitionQualification'] == _retained['currentTransition'] and
            ledger['currentRefreshQualification'] == _retained['currentRefresh'] and
            ledger['additionalRefreshQualification'] == _retained['additionalRefresh'] and
            ledger['retainedAdditionalRefreshPayloadBytes'] == core.ADDITIONAL_REFRESH_INPUT_BYTES and
            ledger['retainedRefreshPayloadBytes'] == core.CURRENT_REFRESH_INPUT_BYTES and
            ledger['retainedTransitionPayloadBytes'] == core.CURRENT_TRANSITION_INPUT_BYTES and
            0 <= ledger['freshPayloadAndELFRangeBytesRead'] and
            ledger['actualPayloadAndELFRangeBytesRead'] == core.RETAINED_INPUT_BYTES+
                core.CURRENT_TRANSITION_INPUT_BYTES+core.CURRENT_REFRESH_INPUT_BYTES+
                core.ADDITIONAL_REFRESH_INPUT_BYTES+
                ledger['freshPayloadAndELFRangeBytesRead'] <= 234881024,
            'reviewed ledger with original, current-transition and genuinely new bytes separately charged')
    preload = ledger['currentPreloadControl']
    current_ns = {row['path']:row['metadata11'] for row in _retained['currentLedger']['namespaces']}
    require(type(preload['completedCurrentChecks']) is int and preload['completedCurrentChecks'] >= 68
            and preload == {'path':'/etc/ld.so.preload','state':'ABSENT_AT_COMPLETED_CHECKS',
                'parentFull11':current_ns['/etc'],'completedCurrentChecks':preload['completedCurrentChecks'],
                'payloadBytesRead':0,'symlinkFollowed':False,'historicalAbsenceClaim':False,
                'configurationInventoryComplete':False},
            'fresh fixed preload absence checks surround all34 actually completed child actions')
    files = ledger['files']
    namespaces = ledger['namespaces']
    links = ledger['symlinks']
    aliases = ledger['logicalAliases']
    require(type(files) is list and len(files) <= 1175 and
            type(namespaces) is list and len(namespaces) <= 1024 and
            type(links) is list and len(links) <= 1024 and
            type(aliases) is list and len(aliases) <= 4096,'finite actual witness counts')
    filemap = {}
    for row in files:
        core.require_pin(row)
        require(row['path'] not in filemap and core.path_allowed(row['path']),
                'unique closed observed physical file path')
        filemap[row['path']] = row
    for old in _retained['currentLedger']['files']:
        require(old['path'] in filemap and all(filemap[old['path']][k] == old[k]
                for k in ('bytes','sha256','metadata11','first16BytesBase64','elf',
                          'retainedOriginalMetadata11','currentMetadataObservationPin')) and
                set(old['roles']) <= set(filemap[old['path']]['roles']) and
                set(old['requestedPaths']) <= set(filemap[old['path']]['requestedPaths']),
                'all50 retained byte/ELF witnesses retain separate original and exact current full11 provenance')
    for source in packet['selectedSources']:
        require(source['path'] in filemap and all(filemap[source['path']][k] == source[k]
                for k in ('bytes','sha256','metadata11')),'all23 exact selected original sources')
    nsmap = {}
    for row in namespaces:
        require(set(row) == {'path','metadata11'} and row['path'] not in nsmap,
                'unique whole namespace witness')
        core.metadata_shape(row['metadata11'])
        path = row['path']
        allowed_ancestors = (*core.SYSTEM_ROOTS,*core.SYSTEM_FILES,*core.PACKAGE_ROOTS,
                             core.GCC_PROGRAM_ROOT)
        require(path == '/' or core.path_allowed(path) or
                any(root.startswith(path+'/') for root in allowed_ancestors),
                'only declared input namespace/ancestor metadata')
        nsmap[path] = row['metadata11']
    require(len({x['path'] for x in links}) == len(links) and
            len({x['path'] for x in aliases}) == len(aliases),'unique links/logical aliases')
    retained_ledger = _retained['currentLedger']
    for old in retained_ledger['namespaces']:
        require(nsmap.get(old['path']) == old['metadata11'],'all23 separately qualified current namespace full11 exact')
    for old in retained_ledger['symlinks']:
        require(old in links,'all16 separately qualified current symlink full11/text rows exact')
    for old in retained_ledger['logicalAliases']:
        require(old in aliases,'all77 retained logical-to-physical mappings exact')
    # This is explicit metadata revalidation of the actual child byte witness.
    # It does not seed a new accepted byte ledger or replay GNU/header payloads.
    for _pass in range(2):
        tick()
        checker = core.Inputs(packet['selectedSources'],input_checkpoint)
        for row in files:
            fd,physical = checker.resolve_open(row['path'],os.O_PATH)
            try:
                require(physical == row['path'] and full11(os.fstat(fd)) == row['metadata11'],
                        'all observed files same full11 in final parent namespace')
            finally:
                os.close(fd)
        for row in aliases:
            require(set(row) == {'path','physicalPath'},'closed actual alias row')
            physical = row['physicalPath']
            is_dir = physical in nsmap and physical not in filemap
            fd,resolved = checker.resolve_open(row['path'],os.O_PATH,directory=is_dir)
            try:
                expected = nsmap[physical] if is_dir else filemap[physical]['metadata11']
                require(resolved == physical and full11(os.fstat(fd)) == expected,
                        'every recorded logical path still resolves to exact actual input')
            finally:
                os.close(fd)
        for row in links:
            require(set(row) == {'path','metadata11','targetBase64'} and
                    core.normalized(row['path']) == row['path'],'closed explicit symlink witness')
            core.metadata_shape(row['metadata11'])
            path = Path(row['path'])
            pfd = opened(path.parent,os.O_PATH | os.O_DIRECTORY)
            try:
                before = os.stat(path.name,dir_fd=pfd,follow_symlinks=False)
                require(stat.S_ISLNK(before.st_mode) and full11(before) == row['metadata11'],
                        'same explicit symlink full11 before readlink')
                target = os.readlink(path.name,dir_fd=pfd)
                require(base64.b64encode(os.fsencode(target)).decode('ascii') == row['targetBase64']
                        and full11(os.stat(path.name,dir_fd=pfd,follow_symlinks=False)) == row['metadata11'],
                        'same exact symlink text and complete metadata')
            finally:
                os.close(pfd)
        for path,meta in nsmap.items():
            require(public_meta(path,True) == meta,'all full11 namespace witnesses unchanged')
        preload_recheck = _input_ledger.audit_preload_control()
    return {'currentTransitionCapsule':core.CURRENT_TRANSITION_CAPSULE_PIN,
            'currentRefreshCapsule':core.CURRENT_REFRESH_CAPSULE_PIN,
            'additionalRefreshCapsule':core.ADDITIONAL_REFRESH_CAPSULE_PIN,
            'currentPreloadAbsence':preload_recheck,'mode':'TWO_METADATA_NAME_SYMLINK_PASSES_OF_ACTUAL_CHILD_BYTE_WITNESS',
            'files':len(files),'namespaces':len(namespaces),'symlinks':len(links),
            'aliases':len(aliases),'payloadBytesReread':0,'complete':True}

def inflate_observation(compressed,terminal):
    require(len(compressed) <= 4194304 and len(compressed) >= 18,'bounded original gzip')
    decoder = zlib.decompressobj(31)
    raw = decoder.decompress(compressed,4194305)
    require(len(raw) <= 4194304 and decoder.eof and not decoder.unused_data and
            not decoder.unconsumed_tail and decoder.flush() == b'',
            'one complete bounded gzip member')
    require(len(raw) == terminal['rawBytes'] and
            hashlib.sha256(raw).hexdigest() == terminal['rawSHA256'] and
            struct.unpack('<II',compressed[-8:]) ==
                (terminal['gzipCRC32'],terminal['gzipISIZE']) ==
                (zlib.crc32(raw)&0xffffffff,len(raw)),
            'whole original raw length/SHA and gzip CRC/ISIZE')
    value = b.parse(raw)
    require(canonical(value)+b'\n' == raw,'exact canonical complete observation')
    return value

def reparse_retained_dry_run(value,core):
    """Only derive claims from retained bytes and the final physically audited ledger."""
    files = {row['path']:row for row in value['inputLedger']['files']}
    aliases = {row['path']:row['physicalPath'] for row in value['inputLedger']['logicalAliases']}
    class Claims:
        def admit(self,requested,role,expected=None):
            requested = core.normalized(requested)
            require(expected is None and requested in aliases,'only an actual final explicit file alias')
            physical = aliases[requested]
            require(physical in files,'printed metadata points to a fully admitted final file')
            record = files[physical]
            require(role in record['roles'],'the original parser assigned this exact final input role')
            if role in core.GCC_METADATA_PATHS:
                require(requested == core.GCC_METADATA_PATHS[role] and
                        physical == core.GCC_METADATA_PATHS[role],
                        'same exact requested and physical metadata-only reported GCC leaf')
            if core.beneath(requested,core.GCC_PROGRAM_ROOT):
                require(requested == core.GCC_PROGRAM_PATHS.get(role) or
                        requested == core.GCC_METADATA_PATHS.get(role),
                        'closed requested GNU program/metadata role')
            if core.beneath(physical,core.GCC_PROGRAM_ROOT):
                require(physical == core.GCC_PROGRAM_PATHS.get(role) or
                        physical == core.GCC_METADATA_PATHS.get(role),
                        'closed physical GNU program/metadata role')
            return json.loads(canonical(record))
    original = _retained['observation']
    tools = {'driver':files[original['policy']['driver']['path']]}
    for row in original['attempts'][3:7]:
        tools[row['parsed']['role']] = files[row['parsed']['input']['path']]
    retained_raw = base64.b64decode(original['attempts'][18]['stderr']['base64'],validate=True)
    parsed = b.dry_run_files(retained_raw,Claims(),tools,core,core.RETAINED_OUTPUT+'/temporary')
    require(value['retainedDryRunNetParsed'] == parsed,
            'exact original dry-run output independently reparses under only the two metadata roles')
    return {'retainedDryRunOutputSHA256':original['attempts'][18]['stderr']['sha256'],
            'parsedMetadataFiles':len(parsed['explicitFilePins']),
            'printedStagesDispatched':0,'payloadBytesReread':0}

def qualify_observation(value,terminal,packet,request_pin,core):
    require(value['schema'] == 'pinkha-journal68-gnu-continuation-observation-v4' and
            value['status'] == 'PROVISIONAL_GNU_OBSERVATION_CANDIDATE_NOT_JOB_ACCEPTANCE' and
            value['completed'] is True and value['error'] is None and not value['finalErrors'] and
            value['allDirectChildrenReaped'] is True and
            value['childLaunchEffectUncertainCount'] == 0,'complete actual provisional observation')
    require(terminal['schema'] == 'pinkha-journal68-gnu-supervisor-continuation-terminal-v4' and
            terminal['status'] == 'SUPERVISOR_OBSERVATION_COMPLETE_REQUIRES_ORIGINAL_F9_AND_JOB' and
            terminal['qualifiedSupervisorOnly'] is True and terminal['error'] is None and
            terminal['allExplicitFDsClosed'] is True and
            all(x is True for x in terminal['finalChecks'].values()),
            'exact qualified supervisor stream after persistence')
    policy = value['policy']
    require(policy['sourceControls'] == value['sourceControls'] and
            policy['sourceControls'] == [request_pin,*_controls] and
            policy['syscallRuleCount'] == 50 and policy['syscallRulesSHA256'] == b.RULE_SHA256 and
            len(policy['negativeControls']) == 15 and
            all(x['passed'] is True for x in policy['negativeControls']) and
            all(int(policy['restrictedStatus'][k],16) == 0 for k in
                ('CapInh','CapPrm','CapEff','CapBnd','CapAmb')) and
            policy['restrictedStatus']['NoNewPrivs'] == '1','original complete policy/source join')
    row = _ledger[0]
    require(policy['leader']['pid'] == policy['leader']['pgid'] == policy['leader']['sid'] == row['pid']
            and policy['leader']['ppid'] == os.getpid() and
            policy['parentProcess'] == b.process_identity(os.getpid()),
            'actual original f9 leader and current parent')
    leader_key = str(row['pid'])+':'+str(policy['leader']['startTicks'])
    require(_observed_group.get(leader_key) == policy['leader'],'independently sampled actual leader identity')
    require(_retained is not None and
            value['retainedPrefixQualification'] == _retained['summary'] and
            value['currentTransitionQualification'] == _retained['currentTransition'] and
            value['currentRefreshQualification'] == _retained['currentRefresh'] and
            value['additionalRefreshQualification'] == _retained['additionalRefresh'] and
            terminal['additionalRefreshCapsule'] == core.ADDITIONAL_REFRESH_CAPSULE_PIN and
            terminal['retainedAdditionalRefreshPayloadBytes'] == core.ADDITIONAL_REFRESH_INPUT_BYTES and
            terminal['currentRefreshCapsule'] == core.CURRENT_REFRESH_CAPSULE_PIN and
            terminal['retainedRefreshPayloadBytes'] == core.CURRENT_REFRESH_INPUT_BYTES and
            terminal['currentTransitionCapsule'] == core.CURRENT_TRANSITION_CAPSULE_PIN and
            terminal['retainedTransitionPayloadBytes'] == core.CURRENT_TRANSITION_INPUT_BYTES and
            value['retainedAttempts'] == _retained['observation']['attempts'] and
            terminal['retainedSuccessfulActions'] == 19 and
            value['retainedOriginalOutputBytes'] == terminal['retainedOriginalOutputBytes'] ==
                core.RETAINED_OUTPUT_BYTES,
            'the original19 successful rows and failed original owner remain unchanged')
    fresh = value['attempts']
    require(type(fresh) is list and len(fresh) == 34 and
            terminal['actualAttempts'] == terminal['actualDirectChildren'] == len(fresh) and
            value['actualDirectChildrenWithHandles'] == len(fresh) and
            value['observedDirectChildIdentities'] == [x['processIdentity'] for x in fresh],
            'exactly34 new actual direct children, never19 synthetic process entries')
    attempts = value['retainedAttempts'] + fresh
    metadata = [x for x in attempts if x['kind'] == 'gcc-metadata']
    dependencies = [x for x in attempts if x['kind'] == 'dependency-preprocessor']
    loaders = [x for x in attempts if x['kind'] == 'target-bound-loader-list']
    require(len(metadata) == 15 and len(dependencies) == 33 and len(loaders) == 5,
            'all fixed48 GCC vectors plus bounded genuine loader actions')
    for expected,actual in zip(packet['metadataCommands'],metadata):
        require(all(actual[k] == expected[k] for k in ('label','argv','cwd','stdin')),
                'unchanged original ordered metadata/dry-run vector')
    for expected,actual in zip(packet['dependencyCommands'],dependencies):
        require(all(actual[k] == expected[k] for k in ('label','argv','cwd','stdin')),
                'unchanged original ordered dependency vector')
    expected_kinds = ['gcc-metadata']*13+['target-bound-loader-list']*len(loaders)+\
                     ['gcc-metadata']*2+['dependency-preprocessor']*33
    require([x['kind'] for x in attempts] == expected_kinds,'exact serial command-family order')
    files = {x['path']:x for x in value['inputLedger']['files']}
    total = 0
    for index,actual in enumerate(attempts):
        require(actual['sequence'] == (index if index < 19 else index-19) and actual['exitCode'] == 0 and
                actual['directReaped'] is True and actual['normalDirectCompletion'] is True and
                actual['forcedCleanup'] is False and not actual['cleanupSignals'] and
                not actual['cleanupErrors'] and all(actual['pipeEOF'].values()) and
                actual['stdinWrittenBytes'] == actual['stdin']['bytes'] and
                0 <= actual['elapsedSeconds'] <= 5,
                'actual normal action/EOF/reap/time proof')
        child = actual['processIdentity']
        owner_pid = 77450 if index < 19 else row['pid']
        require(child['pid'] == actual['pid'] and child['ppid'] == owner_pid and
                child['pgid'] == child['sid'] == owner_pid and child['startTicks'] > 0,
                'retained and fresh children each bind their own original group; no old PID probe')
        for field in ('stdout','stderr'):
            original = actual[field]
            raw = base64.b64decode(original['base64'],validate=True)
            require(len(raw) == original['bytes'] <= 131072 and
                    hashlib.sha256(raw).hexdigest() == original['sha256'],
                    'complete reversible original command output')
            total += len(raw)
        exe = actual['executable']
        require(exe['path'] in files and all(files[exe['path']][k] == exe[k]
                for k in ('bytes','sha256','metadata11')),'actual executed file wholepin in final ledger')
    fresh_total = sum(x[stream]['bytes'] for x in fresh for stream in ('stdout','stderr'))
    require(fresh_total == terminal['originalOutputBytes'] == value['actualOriginalActionOutputBytes']
            and total == fresh_total+core.RETAINED_OUTPUT_BYTES ==
                terminal['combinedOriginalOutputBytes'] == value['combinedOriginalActionOutputBytes']
            and total <= 2097152,'exact retained/fresh output counts under the original combined cap')
    for actual in loaders:
        parsed = actual['parsed']
        target,loader = parsed['target'],parsed['loader']
        require(parsed['targetRole'] in ('driver','cc1','as','collect2','ld') and
                target['path'] in files and loader['path'] in files and
                actual['argv'] == [files[target['path']]['elf']['interpreter'],'--list',target['path']]
                and actual['executable'] == loader and actual['cwd'] == '/var/lib',
                'loader invocation bound to that exact target own PT_INTERP')
    require(value['scope'] == {'gnuMetadataAndDependencyActionsOnly':True,'goInvocations':0,
             'cCompilations':0,'assemblerOrLinkerEntries':0,'testEvents':0,
             'sourceOrCacheMutationAuthorized':False,'futureBuildAcceptance':False,
             'reportedNewBytesArePostProbeWitnesses':True},'explicit no-compile/no-test scope')
    expected_summary = {'metadataActions':13,'loaderRoleRows':5,'retainedLoaderInvocations':5,
        'actualLoaderInvocations':0,'dryRunActions':2,'dependencyActions':33,
        'fixedGCCActions':48,'retainedTopLevelActions':19,'freshTopLevelActions':34,
        'combinedTopLevelActions':53,'actualTopLevelActions':34}
    require(value['commandSummary'] == expected_summary,
            'closed combined coverage without relabeling retained observations as new invocations')
    dry_join = reparse_retained_dry_run(value,core)
    return {'fixedGCCActions':48,'retainedLoaderActions':5,'actualLoaderActions':0,
            'retainedSuccessfulActions':19,'actualActions':34,'combinedActions':53,
            'currentTransitionCapsule':core.CURRENT_TRANSITION_CAPSULE_PIN,
            'priorCurrentLedgerSHA256':_retained['currentTransition']['currentLedgerSHA256'],
            'currentRefreshCapsule':core.CURRENT_REFRESH_CAPSULE_PIN,
            'priorRefreshedLedgerSHA256':_retained['currentRefresh']['currentLedgerSHA256'],
            'additionalRefreshCapsule':core.ADDITIONAL_REFRESH_CAPSULE_PIN,
            'currentLedgerSHA256':_retained['additionalRefresh']['currentLedgerSHA256'],
            'retainedAdditionalRefreshPayloadBytes':core.ADDITIONAL_REFRESH_INPUT_BYTES,
            'retainedRefreshPayloadBytes':core.CURRENT_REFRESH_INPUT_BYTES,
            'retainedTransitionPayloadBytes':core.CURRENT_TRANSITION_INPUT_BYTES,
            'currentPreloadAbsenceRequired':True,
            'retainedOriginalJobStatus':'failed','retainedOriginalExitCode':1,
            'originalOutputBytes':fresh_total,'retainedOutputBytes':core.RETAINED_OUTPUT_BYTES,
            'combinedOriginalOutputBytes':total,'originalF9NormalClosure':True,
            'retainedOriginalGroupClosedNormally':True,'retainedDryRunReparsed':dry_join,
            'allActualVectorsJoined':True,'noFutureRuntimeAcceptance':True}

SUPERVISOR_LOADER = "import hashlib,os,stat,sys,time,signal\np=sys.argv[1]\nassert len(sys.argv)==5 and p==\"/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation8/gnu_boundary_probe.py\"\nassert sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode\ndef require(value,message):\n    if not value:\n        raise RuntimeError('GNU supervisor loader: '+message)\n\nLOADER_SIGNALS = (signal.SIGALRM,signal.SIGTERM,signal.SIGINT)\nLOADER_CUSTODY = {'failed':False,'records':[[None,False,None],[None,False,None]]}\n\ndef loader_acquire(name,flags,parent=None):\n    require(not LOADER_CUSTODY['failed'],'no acquisition after loader custody failure')\n    records = LOADER_CUSTODY['records']\n    record = records[0] if records[0][0] is None else records[1]\n    require(record[0] is None,'bounded two-descriptor supervisor loader')\n    record[1] = False\n    record[2] = None\n    try:\n        previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n        try:\n            record[0] = os.open(name,flags,dir_fd=parent)\n            return record[0]\n        finally:\n            signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n    except BaseException:\n        LOADER_CUSTODY['failed'] = True\n        raise\n\ndef loader_cleanup(keep=None):\n    first_error = None\n    for record in reversed(LOADER_CUSTODY['records']):\n        fd = record[0]\n        if fd is None or (keep is not None and fd == keep):\n            continue\n        if record[1]:\n            if first_error is None:\n                first_error = record[2] or RuntimeError('uncertain loader descriptor is not retried')\n            continue\n        try:\n            previous = signal.pthread_sigmask(signal.SIG_BLOCK,LOADER_SIGNALS)\n            try:\n                record[1] = True\n                os.close(fd)\n                record[0] = None\n            finally:\n                signal.pthread_sigmask(signal.SIG_SETMASK,previous)\n        except BaseException as error:\n            LOADER_CUSTODY['failed'] = True\n            if record[2] is None:\n                record[2] = error\n            if first_error is None:\n                first_error = error\n    if first_error is not None:\n        LOADER_CUSTODY['failed'] = True\n        failure = RuntimeError('GNU supervisor loader: descriptor cleanup failed; '\n                               'descriptor/uncertain/error records ' +\n                               repr(LOADER_CUSTODY['records']))\n        failure.gnu_loader_custody = LOADER_CUSTODY\n        raise failure from first_error\n\ntry:\n d=loader_acquire(\"/\",os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)\n for x in p.split(\"/\")[1:-1]:\n  n=loader_acquire(x,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=d)\n  loader_cleanup(keep=n);d=n\n f=loader_acquire(p.rsplit(\"/\",1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=d)\n try:\n  s=os.fstat(f)\n  ident=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_uid,v.st_gid,v.st_nlink,v.st_size,v.st_blocks,v.st_atime_ns,v.st_mtime_ns,v.st_ctime_ns)\n  assert stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size==91083\n  raw=bytearray()\n  while len(raw)<=91083:\n   part=os.read(f,min(65536,91084-len(raw)))\n   if not part:break\n   raw.extend(part)\n  assert len(raw)==91083 and hashlib.sha256(raw).hexdigest()==\"3a953e3794b149ad56b39cc25b96757090f7d582aa5ee55e4572965e7438e30f\"\n  assert ident(os.fstat(f))==ident(s)==ident(os.stat(p.rsplit(\"/\",1)[1],dir_fd=d,follow_symlinks=False))\n finally:loader_cleanup(keep=d)\nfinally:loader_cleanup()\nassert not LOADER_CUSTODY['failed'] and all(r[0] is None for r in LOADER_CUSTODY['records'])\nsys.argv=sys.argv[1:]\nexec(compile(bytes(raw),p,\"exec\"),{\"__name__\":\"__main__\",\"__file__\":p})\n"

def main():
    global b,_owned,_input_ledger,_controls,_output_created,_setup_prep_allocation,_retained
    require(sys.platform == 'linux' and os.uname().nodename == 'torah-social' and
            os.uname().machine == 'aarch64' and sys.byteorder == 'little' and
            sys.flags.isolated == 1 and sys.flags.optimize == 0 and sys.dont_write_bytecode
            and os.getuid() == os.geteuid() == 0,'isolated unoptimized root on exact GNU host')
    require(len(sys.argv) == 7 and sys.argv[0] == str(SELF) and
            sys.argv[1::2] == ['--preparation-owner-base64','--controller-bytes','--controller-sha256']
            and re.fullmatch('[1-9][0-9]{0,6}',sys.argv[4]) and
            re.fullmatch('[0-9a-f]{64}',sys.argv[6]),'closed required owner/source CLI')
    expected_owner = json.loads(base64.b64decode(sys.argv[2],validate=True).decode('ascii'))
    require(type(expected_owner) is list and len(expected_owner) == 5 and
            all(type(x) is str and x.isdecimal() and x == str(int(x)) for x in expected_owner)
            and expected_owner[0] == '2049' and expected_owner[2:] == ['16832','0','0']
            and int(expected_owner[1]) > 0,'independently supplied actual preparation owner')
    require(signal.getitimer(signal.ITIMER_REAL) == (0.0,0.0),'no inherited parent alarm')
    for number in SIGNALS:
        signal.signal(number,interrupted)
    signal.setitimer(signal.ITIMER_REAL,85)
    for which,limits in ((resource.RLIMIT_AS,(268435456,1073741824)),
            (resource.RLIMIT_NOFILE,(64,128)),(resource.RLIMIT_FSIZE,(8388608,8388608)),
            (resource.RLIMIT_CORE,(0,0))):
        resource.setrlimit(which,limits)
    os.umask(0o077)
    error,terminal_pin,observation_pin = None,None,None
    candidate,qualification = None,None
    try:
        admission = initial_resources()
        require(public_meta('/var/lib',True)[:5] == EXPECTED_PARENT,'fixed observed /var/lib owner')
        _owned[str(PREP)] = private_owner(PREP,expected_owner)
        require(names(PREP) == ['gnu-current-transition.json','gnu-packet.json','gnu-retained-attempt3.json','gnu_boundary_probe.py','gnu_inputs.py','gnu_seam.py'],
                'exact six exclusively installed source, original19 and current-transition controls')
        boundary_raw,boundary_pin = source_read(BOUNDARY,BOUNDARY_PIN['bytes'],BOUNDARY_PIN['sha256'])
        require(git_hash(boundary_raw) == BOUNDARY_PIN['gitBlob'],'whole fixed supervisor Git blob')
        b = load_source(boundary_raw,BOUNDARY,'pinkha_gnu_boundary_helpers')
        b.START,b.DEADLINE = START,DEADLINE
        b._owned = _owned
        require(b.CORE_BYTES == CORE_PIN['bytes'] and b.CORE_SHA256 == CORE_PIN['sha256'] and
                b.PACKET_BYTES == PACKET_PIN['bytes'] and b.PACKET_SHA256 == PACKET_PIN['sha256'] and
                b.RETAINED_BYTES == RETAINED_PIN['bytes'] and
                b.RETAINED_SHA256 == RETAINED_PIN['sha256'] and
                b.TRANSITION_BYTES == TRANSITION_PIN['bytes'] and
                b.TRANSITION_SHA256 == TRANSITION_PIN['sha256'],
                'whole reviewed library/packet/original/current capsule constants reused')
        core_raw,core_pin = source_read(CORE,CORE_PIN['bytes'],CORE_PIN['sha256'])
        packet_raw,packet_pin = source_read(PACKET,PACKET_PIN['bytes'],PACKET_PIN['sha256'])
        retained_raw,retained_pin = source_read(RETAINED,RETAINED_PIN['bytes'],RETAINED_PIN['sha256'])
        transition_raw,transition_pin = source_read(TRANSITION,TRANSITION_PIN['bytes'],TRANSITION_PIN['sha256'])
        own_raw,own_pin = source_read(SELF,int(sys.argv[4]),sys.argv[6])
        require(git_hash(core_raw) == CORE_PIN['gitBlob'] and
                git_hash(packet_raw) == PACKET_PIN['gitBlob'] and
                git_hash(retained_raw) == RETAINED_PIN['gitBlob'] and
                git_hash(transition_raw) == TRANSITION_PIN['gitBlob'],
                'whole fixed core/packet/capsule Git identities')
        source_map = {'parent':own_pin,'supervisor':boundary_pin,'core':core_pin,
                      'packet':packet_pin,'retained':retained_pin,'currentTransition':transition_pin}
        _controls = [source_map[k] for k in sorted(source_map)]
        _setup_prep_allocation = max(int(public_meta(PREP,True)[6]),int(public_meta(PREP,True)[7])*512)
        _setup_prep_allocation += sum(max(int(x['metadata11'][6]),int(x['metadata11'][7])*512)
                                      for x in _controls)
        require(_setup_prep_allocation <= 16777216,'actual complete preparation allocation')
        core = load_source(core_raw,CORE,'pinkha_gnu_inputs_owner')
        packet = b.parse(packet_raw)
        b.packet_shape(packet)
        _input_ledger = core.Inputs(packet['selectedSources'],input_checkpoint)
        _retained = _input_ledger.restore_retained_prefix(retained_raw,packet_raw,transition_raw)
        for source in packet['selectedSources']:
            _input_ledger.admit(source['path'],'source')
        driver = _input_ledger.admit(b.CC,'driver')
        python_path = os.readlink('/proc/self/exe')
        require(core.normalized(python_path) == python_path and core.system_path(python_path),
                'actual system Python executable in finite namespace')
        python = _input_ledger.admit(python_path,'python')
        library = _input_ledger.admit(str(b.LIBRARY),'policy-library')
        require(library['sha256'] == b.LIBRARY_SHA256,'exact previously reviewed seccomp bytes')
        environment = declared_environment()
        current_sources_audit()
        check_resources(initial=True,with_group=False)
        try:
            os.lstat(OUTPUT)
        except FileNotFoundError:
            pass
        else:
            raise RuntimeError('fresh evidence path already exists; no overwrite or retry')
        _owned[str(OUTPUT)] = create_directory(OUTPUT)
        _output_created = True
        # Update the exact shared mutable owner dictionary, not a stale copy.
        b._owned = _owned
        _owned[str(TEMPORARY)] = create_directory(TEMPORARY)
        check_resources(with_group=False)
        before_mounts = b.mountinfo()
        parent_inputs = _input_ledger.summary()
        request = {'schema':'pinkha-journal68-gnu-continuation-boundary-request-v4','sources':source_map,
            'parentProcess':b.process_identity(os.getpid()),'parentNamespaces':b.namespace_ids(),
            'parentMountinfoSHA256':hashlib.sha256(
                ('\n'.join(x['raw'] for x in before_mounts)+'\n').encode()).hexdigest(),
            'environment':environment,'ownedDirectories':dict(_owned),
            'driver':b.as_pin(driver),'python':b.as_pin(python),'policyLibrary':b.as_pin(library),
            'parentInputReadBytes':parent_inputs['freshPayloadAndELFRangeBytesRead'],
            'retainedPrefixQualification':_retained['summary'],
            'currentTransitionQualification':_retained['currentTransition'],
            'currentRefreshQualification':_retained['currentRefresh'],
            'additionalRefreshQualification':_retained['additionalRefresh'],
            'parentInputSummarySHA256':hashlib.sha256(canonical(parent_inputs)).hexdigest(),
            'parentWorkDeadline':WORK_END}
        request_raw = canonical(request)+b'\n'
        require(len(request_raw) <= 65536,'complete bounded original request')
        request_pin = write_owned(REQUEST,request_raw)
        f9_raw = F9_SOURCE.encode('utf-8')
        require(len(f9_raw) == F9_PIN['bytes'] and hashlib.sha256(f9_raw).hexdigest() == F9_PIN['sha256']
                and git_hash(f9_raw) == F9_PIN['gitBlob'],'exact unchanged complete f9 source')
        f9 = load_source(f9_raw,'<whole-e2155-owned-command-source>','pinkha_original_f9')
        f9.install_interrupt_handlers()
        argv = [python['path'],'-I','-B','-c',SUPERVISOR_LOADER,str(BOUNDARY),str(REQUEST),
                str(request_pin['bytes']),request_pin['sha256']]
        remaining = min(60,WORK_END-time.monotonic())
        require(remaining > 10,'enough unchanged outer work interval before one owned launch')
        log,row = f9.run(COMMAND,argv,'/var/lib',environment,remaining,
                         observe,f9_save,digest,_ledger)
        require(len(_ledger) == 1 and row['argv'] == argv and row['cwd'] == '/var/lib' and
                row['exitCode'] == 0 and row['processGroupAbsent'] is True and
                row['forcedCleanup'] is False and not row['signals'] and not row['cleanupErrors']
                and row['stopReason'] is None and 'originalError' not in row and
                'retentionError' not in row,'normal unchanged original f9 closure')
        log_meta = public_meta(log)
        require(0 < int(log_meta[6]) <= 16384,'one bounded actual supervisor terminal log')
        log_raw,log_pin = source_read(log,int(log_meta[6]),row['logSHA256'],16384)
        require(log_pin['metadata11'] == log_meta and log_raw.endswith(b'\n') and
                log_raw.count(b'\n') == 1,'one complete original final supervisor record')
        terminal = b.parse(log_raw)
        require(canonical(terminal)+b'\n' == log_raw,'exact original canonical supervisor stdout')
        observation_pin = terminal['observation']
        b.closed_pin(observation_pin,OUTPUT/'gnu-observation.json.gz')
        require(observation_pin['bytes'] <= 4194304,'bounded exact gzip observation pin')
        compressed = source_audit(observation_pin)
        value = inflate_observation(compressed,terminal)
        ready_pin = terminal['boundaryReady']
        b.closed_pin(ready_pin,OUTPUT/'boundary-ready.json')
        ready_raw = source_audit(ready_pin)
        ready = b.parse(ready_raw)
        require(ready['schema'] == 'pinkha-journal68-gnu-boundary-ready-v1' and
                ready['status'] == 'POLICY_ARMED_BEFORE_GNU_NOT_ACTION_OR_JOB_ACCEPTANCE' and
                ready['request'] == request_pin and ready['policy'] == value['policy'] and
                value['boundaryReady'] == ready_pin,'whole actual pre-action policy artifact')
        qualification = qualify_observation(value,terminal,packet,request_pin,core)
        meta_check = audit_observed_inputs(value['inputLedger'],core,packet)
        current_sources_audit()
        started_pin = next(p for p in _final_pins if p['path'] == str(COMMAND/'started.json'))
        result_pin = next(p for p in _final_pins if p['path'] == str(COMMAND/'result.json'))
        started = b.parse(source_audit(started_pin))
        result = b.parse(source_audit(result_pin))
        require(started['pid'] == row['pid'] and started['argv'] == argv and started['cwd'] == '/var/lib'
                and result == row,'actual unchanged f9 start/result identities')
        originals = [request_pin,ready_pin,log_pin,started_pin,result_pin,observation_pin]
        for pin in originals:
            source_audit(pin)
        check_resources()
        candidate = {'schema':'pinkha-journal68-gnu-owner-continuation-candidate-v4',
            'status':'PROVISIONAL_GNU_METADATA_CANDIDATE_NOT_ORIGINAL_JOB_ACCEPTANCE',
            'sourceControls':_controls,'originalF9Source':F9_PIN,
            'current827MembershipSourceJoin':MEMBERSHIP,'exactPacket':PACKET_PIN,
            'exactCurrentTransitionCapsule':core.CURRENT_TRANSITION_CAPSULE_PIN,
            'exactCurrentRefreshCapsule':core.CURRENT_REFRESH_CAPSULE_PIN,
            'exactAdditionalRefreshCapsule':TRANSITION_PIN,
            'originalOwnedCommand':row,'originalArtifacts':originals,
            'supervisorOriginalTerminal':terminal,'commandQualification':qualification,
            'inputMetadataRecheck':meta_check,'parentInitialInputLedger':parent_inputs,
            'parentInitialResources':admission,'resourceSamples':list(_samples),
            'observedOwnedIdentities':list(_observed_group.values()),
            'positiveGroupAbsenceLatched':_group_absence_latched,
            'ownedDirectories':dict(_owned),'createdArtifacts':list(_created),
            'actualInputReadBytes':value['inputLedger']['actualPayloadAndELFRangeBytesRead'],
            'retainedInputReadBytes':core.RETAINED_INPUT_BYTES,
            'retainedTransitionInputReadBytes':core.CURRENT_TRANSITION_INPUT_BYTES,
            'retainedRefreshInputReadBytes':core.CURRENT_REFRESH_INPUT_BYTES,
            'retainedAdditionalRefreshInputReadBytes':core.ADDITIONAL_REFRESH_INPUT_BYTES,
            'freshInputReadBytes':value['inputLedger']['freshPayloadAndELFRangeBytesRead'],
            'retainedPrefixQualification':_retained['summary'],
            'currentTransitionQualification':_retained['currentTransition'],
            'currentRefreshQualification':_retained['currentRefresh'],
            'additionalRefreshQualification':_retained['additionalRefresh'],
            'elapsedBeforeCandidateSeconds':time.monotonic()-START,
            'limits':{'outerSeconds':90,'hardAlarmSeconds':85,'parentSeconds':75,
                      'ownedGroupMaximumSeconds':60,'perActionSeconds':5,
                      'workSeconds':50,'ownedPreparationAndEvidenceBytes':16777216,
                      'rootLiveBytes':1073741824,'developmentLiveBytes':536870912,
                      'groupSampledRSSBytes':536870912,'parentSampledRSSBytes':268435456},
            'scope':{'actualGNUObservationsOnly':True,'goInvocations':0,'cCompilations':0,
                     'testEvents':0,'futureJournalOrNativeAcceptance':False,
                     'requiresOriginalSuccessfulJobAndFinalStdout':True}}
        terminal_pin = write_owned(CANDIDATE,canonical(candidate)+b'\n')
        # The candidate is never rewritten. These checks occur AFTER its entire
        # persisted readback and are joined only by the final original stream.
        audit_observed_inputs(value['inputLedger'],core,packet)
        current_sources_audit()
        for pin in [*originals,terminal_pin]:
            source_audit(pin)
        require(names(OUTPUT) == ['boundary-ready.json','commands','gnu-observation.json.gz',
                                 'request.json','temporary','terminal-candidate.json']
                and names(OUTPUT/'commands') == ['gnu-metadata'] and
                names(COMMAND) == ['original.log','result.json','started.json'],
                'closed complete final owned membership')
        check_resources()
        require(_group_absence_latched and not b.FDS and not b.SOCKETS,
                'positive group absence latched and all explicit parent helper FDs closed')
        final = {'schema':'pinkha-journal68-gnu-owner-continuation-qualified-stdout-v4',
            'status':'GNU_METADATA_AND_DEPENDENCY_OBSERVATION_COMPLETE_NOT_COMPILE_OR_TEST_ACCEPTANCE',
            'terminalCandidate':terminal_pin,'observation':observation_pin,'boundaryReady':ready_pin,
            'originalF9Started':started_pin,'originalF9Result':result_pin,'originalF9Log':log_pin,
            'qualification':qualification,'ownedDirectories':dict(_owned),
            'allSourcesAndActualInputMetadataRecheckedAfterPersistence':True,
            'postWriteResourcesQualified':True,'originalGroupClosedNormally':True,
            'requiresOriginalJobSucceededZeroNontruncated':True,'actualTestEvents':0,
            'elapsedSeconds':time.monotonic()-START}
        wire = canonical(final)+b'\n'
        require(len(wire) <= 16384,'bounded sole qualified terminal wire')
        tick()
        sys.stdout.buffer.write(wire)
        sys.stdout.buffer.flush()
        tick()
        signal.setitimer(signal.ITIMER_REAL,0)
        return 0
    except BaseException as exc:
        error = {'type':type(exc).__name__,'message':str(exc)[:2048]}
        # Original failed logs/receipts and any partial new artifacts remain.
        # The owner never retries, removes files or reports a provisional PASS.
        failure = {'schema':'pinkha-journal68-gnu-owner-failure-v1','status':'FAIL',
            'error':error,'createdArtifacts':list(_created),'declaredOwnedCommands':1,
            'actualOwnedCommandRows':len(_ledger),
            'actualKnownGroupIDs':[x.get('pid') for x in _ledger if x.get('pid') is not None],
            'originalF9Rows':_ledger,'terminalCandidate':terminal_pin,'observation':observation_pin,
            'originalJobQualification':False,'testEvents':0,'elapsedSeconds':time.monotonic()-START}
        wire = canonical(failure)+b'\n'
        if len(wire) > 16384:
            wire = canonical({'schema':failure['schema'],'status':'FAIL','error':error,
                    'createdArtifacts':list(_created),'failureRowsFitTransport':False,
                    'originalArtifactsPreserved':True,'testEvents':0})+b'\n'
        try:
            sys.stdout.buffer.write(wire)
            sys.stdout.buffer.flush()
        finally:
            return 1

if __name__ == '__main__':
    raise SystemExit(main())
