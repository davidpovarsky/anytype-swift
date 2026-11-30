import sys
sys.dont_write_bytecode=True
import os,stat,json,time,resource,signal
P="/var/lib/sentinelx/uploads/pinkha-w1-any904-metadata-controls-20261129-transfer1/install_metadata_any904_controls.py"
START=time.monotonic()
FDS=[]  # Ordered observed handles only; HANDLES retains every ownership record.
HANDLES=[None]*32
FD_FAILED=False
CLOSE_ERRORS=[]
STOP={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
ROWS=[]
def need(v,s):
 if not v:raise RuntimeError(s)
def ident(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def check():need(time.monotonic()-START<10,"ten-second bound")
def alarm(n,f):raise TimeoutError("ten-second bound")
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

for number in STOP:signal.signal(number,alarm)
signal.pthread_sigmask(signal.SIG_UNBLOCK,STOP)
signal.setitimer(signal.ITIMER_REAL,10)
R={"schema":"pinkha-fixed-upload-path-metadata-v1","path":P,"status":"FAIL","payloadBytesRead":0,"children":0,"targetWrites":0}
try:
 R["resourceLimits"]=[]
 for name,kind,wanted in (("AS",resource.RLIMIT_AS,(67108864,67108864)),("CPU",resource.RLIMIT_CPU,(2,3)),("NOFILE",resource.RLIMIT_NOFILE,(32,32)),("FSIZE",resource.RLIMIT_FSIZE,(0,0))):
  before=resource.getrlimit(kind)
  applied=tuple(cap if old==resource.RLIM_INFINITY else min(old,cap) for old,cap in zip(before,wanted))
  resource.setrlimit(kind,applied)
  need(resource.getrlimit(kind)==applied,"preserved-or-lowered original metadata limits")
  R["resourceLimits"].append({"name":name,"before":list(before),"requested":list(wanted),"applied":list(applied)})
 need(os.uname().nodename=="torah-social" and os.geteuid()==0,"fixed Oracle")
 flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
 d=acquire("/",flags);FDS.append(d);root=ident(os.fstat(d));need(root[:5]==["2049","2","16877","0","0"],"ROOT owner")
 path=""
 ROWS.append({"path":"/","fullMetadata11":root})
 for part in P.split("/")[1:-1]:
  check();before=ident(os.stat(part,dir_fd=d,follow_symlinks=False));need(stat.S_ISDIR(int(before[2])),"physical directory")
  q=acquire(part,flags,dir_fd=d);FDS.append(q);need(ident(os.fstat(q))==before and ident(os.stat(part,dir_fd=d,follow_symlinks=False))==before,"directory before/open/path")
  path+="/"+part;ROWS.append({"path":path,"fullMetadata11":before});d=q
 name=P.rsplit("/",1)[1];before=ident(os.stat(name,dir_fd=d,follow_symlinks=False))
 need(stat.S_ISREG(int(before[2])) and before[5:7]==["1","2873258"],"regular exact length one link")
 f=acquire(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=d);FDS.append(f)
 need(ident(os.fstat(f))==before and ident(os.stat(name,dir_fd=d,follow_symlinks=False))==before,"leaf before/open/after")
 for i,row in enumerate(ROWS):
  check();now=ident(os.fstat(FDS[i]));need(now[:5]==row["fullMetadata11"][:5],"owner unchanged")
  if i:need(ident(os.stat(row["path"].rsplit("/",1)[1],dir_fd=FDS[i-1],follow_symlinks=False))==now,"name descriptor equality")
 need(ident(os.fstat(d))==ROWS[-1]["fullMetadata11"],"exclusive parent full11")
 need(ident(os.fstat(f))==before and ident(os.stat(name,dir_fd=d,follow_symlinks=False))==before,"leaf final full11")
 R.update(status="METADATA_OBSERVED_NO_PAYLOAD_OR_EXECUTION",ancestors=ROWS,leaf=before,allLifetimeChecksPassed=True)
except BaseException as e:
 R["status"]="FAIL"
 R["error"]=type(e).__name__+": "+str(e)[:1000]
finally:
 previous=signal.pthread_sigmask(signal.SIG_BLOCK,STOP)
 try:
  for row in reversed(HANDLES):
   if row is not None and row[0] is not None and not row[2]:
    try:release(row[0])
    except BaseException:pass
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
R["cleanupErrors"]=CLOSE_ERRORS
R["unresolvedDescriptorCustody"]=[{"fd":row[0],"path":row[1],"uncertain":row[2]} for row in HANDLES if row is not None]
R["allOwnedDescriptorsClosed"]=not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES)
if not R["allOwnedDescriptorsClosed"]:R["status"]="FAIL"
R["seconds"]=time.monotonic()-START
raw=json.dumps(R,sort_keys=True,separators=(",",":"))+"\n";need(len(raw.encode())<=65536,"bounded output");check();sys.stdout.write(raw);sys.stdout.flush();check()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if R["status"]=="METADATA_OBSERVED_NO_PAYLOAD_OR_EXECUTION" else 1)
