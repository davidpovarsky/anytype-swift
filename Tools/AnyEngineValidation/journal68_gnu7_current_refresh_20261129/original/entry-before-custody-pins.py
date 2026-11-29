#!/usr/bin/env python3
"""Same-PID isolated NOATIME source entry for the one fixed GNU owner."""
import os
import sys
import time

PATH = '/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation7/gnu_seam.py'
BYTES = 64174
SHA256 = 'dea07a56653c3eedf4234e7c55aadc6406718172cd356b3f2e9edf91562585a3'
MARKER = '--pinkha-gnu-entry-deadline-ns='
args = list(sys.argv[1:])
deadline_ns = time.monotonic_ns()+5000000000
if args and args[0].startswith(MARKER):
    value = args.pop(0)[len(MARKER):]
    if not value.isdecimal() or len(value) > 30:
        raise SystemExit('invalid one-use GNU entry deadline')
    deadline_ns = int(value)
    if not (0 < deadline_ns-time.monotonic_ns() <= 5000000000):
        raise SystemExit('expired or enlarged GNU entry deadline')
if sys.flags.optimize != 0:
    raise SystemExit('unoptimized Python is mandatory')
if not (sys.flags.isolated == 1 and sys.dont_write_bytecode):
    if len(args) != 6 or not os.path.isabs(sys.executable):
        raise SystemExit('closed same-PID isolation entry')
    os.execv(sys.executable,[sys.executable,'-I','-B',sys.argv[0],
                            MARKER+str(deadline_ns),*args])
    raise SystemExit('same-PID exec did not replace this interpreter')

import signal
def expired(_number,_frame):
    raise RuntimeError('five-second GNU source-entry deadline')
signal.signal(signal.SIGALRM,expired)
signal.setitimer(signal.ITIMER_REAL,max(.001,(deadline_ns-time.monotonic_ns())/1e9))
import base64
import hashlib
import json
import stat

def require(value,message):
    if not value:
        raise RuntimeError('GNU source entry: '+message)

def tick():
    require(time.monotonic_ns() < deadline_ns,'same original finite entry interval')

def full11(s):
    return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,
            s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)

tick()
require(sys.platform == 'linux' and os.uname().nodename == 'torah-social' and
        os.uname().machine == 'aarch64' and os.getuid() == os.geteuid() == 0,
        'exact existing Oracle host and owner')
require(len(args) == 6 and args[0::2] ==
        ['--preparation-owner-base64','--controller-bytes','--controller-sha256'] and
        args[3] == str(BYTES) and args[5] == SHA256,
        'all six original owner/source tokens, exact fixed source pin')
require(len(args[1]) <= 256,'bounded actual preparation owner')
owner = json.loads(base64.b64decode(args[1],validate=True).decode('ascii'))
require(type(owner) is list and len(owner) == 5 and
        all(type(x) is str and x.isdecimal() and x == str(int(x)) for x in owner) and
        owner[0] == '2049' and owner[2:] == ['16832','0','0'] and int(owner[1]) > 0,
        'actual independently supplied private preparation identity')
fds = []
try:
    fd = os.open('/',os.O_PATH | os.O_DIRECTORY | os.O_CLOEXEC)
    fds.append(fd)
    for index,name in enumerate(PATH.split('/')[1:-1]):
        tick()
        new = os.open(name,os.O_PATH | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,dir_fd=fd)
        fds.append(new)
        os.close(fd)
        fds.remove(fd)
        fd = new
        if index == 1:
            require([str(x) for x in full11(os.fstat(fd))[:5]] ==
                    ['2049','83657','16877','0','0'],'exact observed /var/lib owner')
    require([str(x) for x in full11(os.fstat(fd))[:5]] == owner,
            'same actually installed preparation directory')
    source = os.open('gnu_seam.py',os.O_RDONLY | os.O_NOFOLLOW | os.O_NOATIME | os.O_CLOEXEC,
                     dir_fd=fd)
    fds.append(source)
    before = os.fstat(source)
    require(stat.S_ISREG(before.st_mode) and before.st_uid == before.st_gid == 0 and
            before.st_nlink == 1 and stat.S_IMODE(before.st_mode) == 0o600 and
            before.st_size == BYTES,'exact private whole source file')
    raw = bytearray()
    while len(raw) <= BYTES:
        tick()
        part = os.read(source,min(65536,BYTES-len(raw)+1))
        if not part:
            break
        raw.extend(part)
    require(len(raw) == BYTES and hashlib.sha256(raw).hexdigest() == SHA256 and
            full11(os.fstat(source)) == full11(before) ==
            full11(os.stat('gnu_seam.py',dir_fd=fd,follow_symlinks=False)),
            'whole NOATIME source and complete discovery/open/final identity')
    program = compile(bytes(raw),PATH,'exec')
    tick()
finally:
    for fd in reversed(fds):
        os.close(fd)
sys.argv = [PATH,*args]
tick()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,signal.SIG_DFL)
exec(program,{'__name__':'__main__','__file__':PATH})
