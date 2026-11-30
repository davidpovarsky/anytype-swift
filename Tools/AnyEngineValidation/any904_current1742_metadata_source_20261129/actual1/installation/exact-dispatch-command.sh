/usr/bin/python3 -I -B -c 'import sys
sys.dont_write_bytecode=True
import os,stat,hashlib,time,signal,resource
P="/var/lib/sentinelx/uploads/pinkha-w1-any904-metadata-controls-20261129-transfer1/install_metadata_any904_controls.py"
N=2873258
SHA="ac6633532abd50b5dd05edd42017d7a70e1359f926547a36d82e9be8dea703ca"
GIT="656dc64a2c48ef0617b6e2de899837c3270ab7fa"
OWNERS=[["2049","83656","16877","0","0"],["2049","83657","16877","0","0"],["2049","2884912","16877","995","986"],["2049","2884913","16877","995","986"],["2049","2913905","16877","0","0"]]
SOURCE_META=["2049","2913906","33188","0","0","1","2873258","5616","1795992360772292087","1795992360776292110","1795992360776292110"]
PARENT_META=["2049","2913905","16877","0","0","2","4096","8","1795992360770292075","1795992360776292110","1795992360776292110"]
START=time.monotonic()
HANDLES=[None]*32
FD_FAILED=False
CLOSE_ERRORS=[]
ENTRY_ERROR=None
STOP={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
LINKS=[]
def need(ok,message):
 if not ok: raise RuntimeError("SDK838 installer source bootstrap: "+message)
def check(): need(time.monotonic()-START<10,"ten-second bound")
def ident(s):
 return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def alarm(n,f): raise TimeoutError("installer bootstrap10s")
check_time=check
def acquire(path, flags, dir_fd=None):
    check_time()
    need(not FD_FAILED, "sticky descriptor custody failure")
    index = next((i for i, row in enumerate(HANDLES) if row is None), None)
    need(index is not None, "fixed32 descriptor custody bound")
    row = [None, os.fsdecode(path), False]
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        HANDLES[index] = row
        try:
            fd = os.open(path, flags, dir_fd=dir_fd)
        except BaseException:
            HANDLES[index] = None
            raise
        row[0] = fd
        return fd
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
def release(fd):
    global FD_FAILED
    index = next((i for i, row in enumerate(HANDLES)
                  if row is not None and row[0] == fd), None)
    need(index is not None and not HANDLES[index][2],
         "one owned close; never retry a retained uncertain descriptor")
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, STOP)
    try:
        row = HANDLES[index]
        row[2] = True
        try:
            os.close(fd)
            HANDLES[index] = None
        except BaseException as error:
            FD_FAILED = True
            CLOSE_ERRORS.append({"fd": fd, "path": row[1],
                                 "error": type(error).__name__ + ": " + str(error)[:200]})
            raise
    finally:
        signal.pthread_sigmask(signal.SIG_SETMASK, previous)
need(sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0 and len(sys.argv)==1,"isolated unchanged Python")
need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,"authorized Root Oracle")
need(type(OWNERS) is list and len(OWNERS)==len(P.split("/")[1:-1]) and
     all(type(row) is list and len(row)==5 and all(type(x) is str and x.isdigit() for x in row) for row in OWNERS),
     "complete genuine observed ancestor binding is mandatory")
need(type(SOURCE_META) is list and len(SOURCE_META)==11 and
     type(PARENT_META) is list and len(PARENT_META)==11 and
     all(type(x) is str and x.isdigit() for row in (SOURCE_META,PARENT_META) for x in row),
     "genuine whole source and parent full11 bindings are mandatory")
for kind,wanted in ((resource.RLIMIT_AS,(268435456,4294967296)),
                    (resource.RLIMIT_CPU,(30,40)),
                    (resource.RLIMIT_NOFILE,(64,64)),
                    (resource.RLIMIT_CORE,(0,0))):
 before=resource.getrlimit(kind)
 applied=tuple(cap if old==resource.RLIM_INFINITY else min(old,cap) for old,cap in zip(before,wanted))
 resource.setrlimit(kind,applied)
 need(resource.getrlimit(kind)==applied,"preserved-or-lowered original bootstrap limits")
for number in STOP:signal.signal(number,alarm)
signal.pthread_sigmask(signal.SIG_UNBLOCK,STOP)
signal.setitimer(signal.ITIMER_REAL,10)
flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
try:
 d=acquire("/",flags);root_fd=d
 root=ident(os.fstat(d));need(root[:5]==["2049","2","16877","0","0"],"ROOT owner")
 need(len(OWNERS)==len(P.split("/")[1:-1]),"complete observed ancestor identities")
 for part,expected in zip(P.split("/")[1:-1],OWNERS):
  check();before=ident(os.stat(part,dir_fd=d,follow_symlinks=False))
  need(stat.S_ISDIR(int(before[2])) and before[:5]==expected,"exact observed physical ancestor owner")
  q=acquire(part,flags,dir_fd=d)
  need(ident(os.fstat(q))==before and ident(os.stat(part,dir_fd=d,follow_symlinks=False))==before,"ancestor before/open/path")
  LINKS.append((d,part,q,before));d=q
 name=P.rsplit("/",1)[1]
 before=ident(os.stat(name,dir_fd=d,follow_symlinks=False))
 need(before==SOURCE_META and before[0]=="2049" and before[2:7]==["33188","0","0","1",str(N)],"exact observed root-owned source full11")
 f=acquire(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=d)
 need(ident(os.fstat(f))==before,"source before/open full11")
 pieces=[];total=0
 while True:
  check();part=os.read(f,min(65536,N+1-total))
  if not part:break
  total+=len(part);need(total<=N,"source grew");pieces.append(part)
 raw=b"".join(pieces)
 need(len(raw)==N and hashlib.sha256(raw).hexdigest()==SHA and hashlib.sha1(b"blob "+str(N).encode()+b"\0"+raw).hexdigest()==GIT,"whole exact installed source")
 need(ident(os.fstat(f))==before and ident(os.stat(name,dir_fd=d,follow_symlinks=False))==before,"source after/final full11")
 for parent,part,fd,old in LINKS:
  current=ident(os.fstat(fd))
  need(current[:5]==old[:5] and ident(os.stat(part,dir_fd=parent,follow_symlinks=False))==current,"final physical ancestor bindings")
 need(ident(os.fstat(d))==LINKS[-1][3]==PARENT_META,"observed exclusive uploaded source parent full11")
 need(ident(os.fstat(root_fd))[:5]==root[:5] and ident(os.lstat("/"))[:5]==root[:5],"ROOT final owner")
 code=compile(raw,P,"exec",dont_inherit=True,optimize=0)
 check()
except BaseException as error:
 ENTRY_ERROR=error
finally:
 previous=signal.pthread_sigmask(signal.SIG_BLOCK,STOP)
 try:
  for row in reversed(HANDLES):
   if row is not None and row[0] is not None and not row[2]:
    try:release(row[0])
    except BaseException:pass
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
if ENTRY_ERROR is not None:raise ENTRY_ERROR
need(not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES),
     "positive complete source-bootstrap descriptor closure before execution")
check()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,signal.SIG_DFL)
sys.argv=[P]
exec(code,{"__name__":"__main__","__file__":P,"__builtins__":__builtins__})
'