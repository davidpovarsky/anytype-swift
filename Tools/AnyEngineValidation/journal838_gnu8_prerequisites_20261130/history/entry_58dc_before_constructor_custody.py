#!/usr/bin/env python3
"""One fixed journal source owner, same-PID isolated entry and independent inputs."""
import os
import sys
import time

PATH='/mnt/development/projects/evidence/pinkha-c-journal68-sdk838-component-20261129-shm-preparation1/qualify_journal68.py'
BYTES=83141
SHA256='5674fc72a36db19b19dd89452a5c200aaf42cd9ec50b909e394c09c6d5c20128'
GIT_BLOB='c6569b30d96a80a8f28995efc7d6b0564183ec90'
MARKER='--pinkha-journal68-entry-deadline-ns='
args=list(sys.argv[1:])
deadline_ns=time.monotonic_ns()+5000000000
if args and args[0].startswith(MARKER):
    value=args.pop(0)[len(MARKER):]
    if not value.isdecimal() or len(value)>30:
        raise SystemExit('invalid one-use journal entry deadline')
    deadline_ns=int(value)
    if not 0<deadline_ns-time.monotonic_ns()<=5000000000:
        raise SystemExit('expired or enlarged journal entry interval')
if sys.flags.optimize!=0:
    raise SystemExit('unoptimized Python is mandatory')
if not (sys.flags.isolated==1 and sys.dont_write_bytecode):
    if len(args)!=12 or not os.path.isabs(sys.executable):
        raise SystemExit('closed same-PID journal isolation entry')
    os.execv(sys.executable,[sys.executable,'-I','-B',sys.argv[0],
                            MARKER+str(deadline_ns),*args])
    raise SystemExit('same-PID exec did not replace this interpreter')

import hashlib
import re
import signal
import stat

def require(value,message):
    if not value:raise RuntimeError('journal68 source entry: '+message)

def tick():
    require(time.monotonic_ns()<deadline_ns,'same original finite entry interval')

def expired(_number,_frame):
    raise RuntimeError('five-second journal source-entry deadline')

def full11(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,
            s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)

ENTRY_SIGNALS = (signal.SIGALRM,signal.SIGTERM,signal.SIGINT)
ENTRY_CUSTODY = {'failed':False,'records':[[None,False,None],[None,False,None]]}

def entry_acquire(name,flags,parent=None):
    require(not ENTRY_CUSTODY['failed'],'no acquisition after entry custody failure')
    records = ENTRY_CUSTODY['records']
    record = records[0] if records[0][0] is None else records[1]
    require(record[0] is None,'bounded two-descriptor source entry')
    record[1] = False
    record[2] = None
    try:
        previous = signal.pthread_sigmask(signal.SIG_BLOCK,ENTRY_SIGNALS)
        try:
            record[0] = os.open(name,flags,dir_fd=parent)
            os.set_inheritable(record[0],False)
            return record[0]
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK,previous)
    except BaseException:
        ENTRY_CUSTODY['failed'] = True
        raise

def entry_cleanup(keep=None):
    first_error = None
    for record in reversed(ENTRY_CUSTODY['records']):
        fd = record[0]
        if fd is None or (keep is not None and fd == keep):
            continue
        if record[1]:
            if first_error is None:
                first_error = record[2] or RuntimeError('uncertain entry descriptor is not retried')
            continue
        try:
            previous = signal.pthread_sigmask(signal.SIG_BLOCK,ENTRY_SIGNALS)
            try:
                record[1] = True
                os.close(fd)
                record[0] = None
            finally:
                signal.pthread_sigmask(signal.SIG_SETMASK,previous)
        except BaseException as error:
            ENTRY_CUSTODY['failed'] = True
            if record[2] is None:
                record[2] = error
            if first_error is None:
                first_error = error
    if first_error is not None:
        ENTRY_CUSTODY['failed'] = True
        failure = RuntimeError('journal68 source entry: descriptor cleanup failed; '
                               'descriptor/uncertain/error records ' +
                               repr(ENTRY_CUSTODY['records']))
        failure.gnu_entry_custody = ENTRY_CUSTODY
        raise failure from first_error

signal.signal(signal.SIGALRM,expired)
signal.setitimer(signal.ITIMER_REAL,max(.001,(deadline_ns-time.monotonic_ns())/1e9))
tick()
require(sys.platform=='linux' and os.uname().nodename=='torah-social' and
        os.uname().machine=='aarch64' and os.getuid()==os.geteuid()==0,
        'exact existing Oracle host and owner')
require(len(args)==12 and args[0::2]==[
        '--source-bytes','--source-sha256','--source-git-blob','--preparation-inode',
        '--inputs-bytes','--inputs-sha256'] and
        args[1]==str(BYTES) and args[3]==SHA256 and args[5]==GIT_BLOB and
        re.fullmatch('[1-9][0-9]{0,19}',args[7]) and
        re.fullmatch('[1-9][0-9]{0,5}',args[9]) and int(args[9])<=65536 and
        re.fullmatch('[0-9a-f]{64}',args[11]),
        'all twelve closed source/actual-owner/independent-input tokens')
owner=(2064,int(args[7]),16832,0,0)
try:
    fd=entry_acquire('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
    for index,name in enumerate(PATH.split('/')[1:-1]):
        tick()
        new=entry_acquire(name,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,parent=fd)
        entry_cleanup(keep=new);fd=new
        if index==3:
            require(full11(os.fstat(fd))[:5]==(2064,28196,17917,1001,1002),
                    'exact observed physical evidence parent')
    require(full11(os.fstat(fd))[:5]==owner,'same actual installed preparation owner')
    source=entry_acquire('qualify_journal68.py',
        os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,parent=fd)
    before=os.fstat(source)
    require(stat.S_ISREG(before.st_mode) and before.st_uid==before.st_gid==0 and
            before.st_nlink==1 and stat.S_IMODE(before.st_mode)==0o600 and
            before.st_size==BYTES and 0<BYTES<=131072,
            'exact private bounded whole source file')
    raw=bytearray()
    while len(raw)<=BYTES:
        tick()
        part=os.read(source,min(65536,BYTES-len(raw)+1))
        if not part:break
        raw.extend(part)
    require(len(raw)==BYTES and hashlib.sha256(raw).hexdigest()==SHA256 and
            hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==GIT_BLOB and
            full11(os.fstat(source))==full11(before)==
            full11(os.stat('qualify_journal68.py',dir_fd=fd,follow_symlinks=False)) and
            full11(os.fstat(fd))[:5]==owner,
            'whole NOATIME source SHA/Git and exact source/owner identities')
    program=compile(bytes(raw),PATH,'exec')
    tick()
finally:
    entry_cleanup()
require(not ENTRY_CUSTODY['failed'] and
        all(record[0] is None for record in ENTRY_CUSTODY['records']),
        'positive complete source-descriptor closure before parent execution')
sys.argv=[PATH,*args]
tick()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,signal.SIG_DFL)
exec(program,{'__name__':'__main__','__file__':PATH})
