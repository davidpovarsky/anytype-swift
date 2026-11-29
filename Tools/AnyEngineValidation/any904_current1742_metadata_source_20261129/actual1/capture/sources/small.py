import sys
sys.dont_write_bytecode=True
import os,stat,hashlib,json,time,signal,resource,base64,zlib,struct,fcntl
SPECS=json.loads("[{\"path\":\"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/result.json\",\"bytes\":145446,\"sha256\":\"12b29386abdf079cae022a2bd4add88faecee3eaecf3079344cc5d0231e066ba\"},{\"path\":\"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/terminal-candidate.json\",\"bytes\":1164,\"sha256\":\"2f07d3e71b07121c898e1de10593efc65db4715ac875532a38129060574ad3ad\"},{\"path\":\"/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1/module-cache-view-any-tests-receipt.json\",\"bytes\":7998,\"sha256\":\"bc2b9bf0b83dcefa2c74cd552aa55e475674d13ee1ece0de04c901ac3bf31089\"}]")
SPEC_SHA="15325417ca991fa8da63fc518128dd9d95ccf767d3918a9385b612730a53d031"
ROOT="/var/lib/pinkha-w1-structural-native56-current1742-20261129-metadata1"
START=time.monotonic()
HANDLES=[None]*32
FD_FAILED=False
CLOSE_ERRORS=[]
STOP={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
LIMITS=[]
FILES=[]
PARENTS=[]
READ_BYTES=0
READ_REQUESTED=0
READ_CALLS=0
ERROR=None
OLD_HANDLER=None
TIMER_INSTALLED=False
RESTORE_ERRORS=[]
INITIAL_RSS=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
def need(ok,message):
 if not ok:raise RuntimeError("exact artifact capture: "+message)
def check_time():need(time.monotonic()-START<10,"ten-second deadline")
def meta(s):
 return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def alarm(_sig,_frame):raise TimeoutError("exact artifact capture10s")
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

def read_one(spec):
 global READ_BYTES,READ_REQUESTED,READ_CALLS
 check_time()
 path=spec["path"]
 need(set(spec)=={"path","bytes","sha256"} and path.startswith(ROOT+"/") and
      ".." not in path.split("/") and "//" not in path and "\\" not in path and
      type(spec["bytes"]) is int and 0<spec["bytes"]<=3145728 and
      len(spec["sha256"])==64 and all(c in "0123456789abcdef" for c in spec["sha256"]),
      "fixed finite original artifact specification")
 start_handles={id(x) for x in HANDLES if x is not None}
 flags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 parent=acquire("/",flags)
 links=[]
 built=""
 for name in path.split("/")[1:-1]:
  check_time()
  before=meta(os.stat(name,dir_fd=parent,follow_symlinks=False))
  need(before[0]=="2049" and stat.S_ISDIR(int(before[2])) and before[3:5]==["0","0"],"physical Root-owned ancestor")
  child=acquire(name,flags,dir_fd=parent)
  need(meta(os.fstat(child))==before==meta(os.stat(name,dir_fd=parent,follow_symlinks=False)),"ancestor before/open/name")
  built+="/"+name
  if built==ROOT:need(before[2]=="16832","private actual output root")
  links.append((parent,name,child,before,built))
  parent=child
 leaf=path.rsplit("/",1)[1]
 before=meta(os.stat(leaf,dir_fd=parent,follow_symlinks=False))
 need(before[0]=="2049" and before[2:7]==["33152","0","0","1",str(spec["bytes"])],"exact private ordinary artifact")
 fd=acquire(leaf,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_NONBLOCK|os.O_CLOEXEC,dir_fd=parent)
 need(meta(os.fstat(fd))==before,"before/open full11")
 opened_flags=fcntl.fcntl(fd,fcntl.F_GETFL)
 need(opened_flags&os.O_NOATIME and opened_flags&os.O_NONBLOCK and
      opened_flags&os.O_NOFOLLOW and (opened_flags&os.O_ACCMODE)==os.O_RDONLY and
      not os.get_inheritable(fd),"ordinary readonly noninheritable NOATIME flags")
 data=bytearray()
 while True:
  check_time()
  count=min(65536,spec["bytes"]+1-len(data))
  need(count>0 and READ_CALLS<128 and READ_REQUESTED+count<=4194432,"prospective whole-artifact read ceiling")
  READ_CALLS+=1;READ_REQUESTED+=count
  part=os.read(fd,count)
  READ_BYTES+=len(part)
  if not part:break
  need(len(data)+len(part)<=spec["bytes"],"artifact did not grow")
  data.extend(part)
 raw=bytes(data)
 need(len(raw)==spec["bytes"] and hashlib.sha256(raw).hexdigest()==spec["sha256"],"complete original artifact bytes/SHA")
 need(meta(os.fstat(fd))==before==meta(os.stat(leaf,dir_fd=parent,follow_symlinks=False)),"artifact after/name full11")
 for p,name,c,old,built in links:
  current=meta(os.fstat(c))
  need(current[:5]==old[:5] and current==meta(os.stat(name,dir_fd=p,follow_symlinks=False)),"final physical ancestor binding")
 PARENTS.append({"path":path,"outputOwner":next(old[:5] for p,n,c,old,built in links if built==ROOT)})
 FILES.append({"path":path,"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
  "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest(),
  "fullMetadata11":before,"bodyBase64":base64.b64encode(raw).decode("ascii"),
  "completeBeforeOpenAfterNamedFull11Exact":True,"observedNoAtime":True})
 for row in reversed(HANDLES):
  if row is not None and id(row) not in start_handles and row[0] is not None and not row[2]:release(row[0])
 need(not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES),"positive complete per-artifact descriptor closure")
try:
 need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and
      os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,"authorized Root Oracle")
 need(len(sys.argv)==3 and sys.argv[1]=="--offset" and sys.argv[2].isascii() and
      sys.argv[2].isdecimal() and str(int(sys.argv[2]))==sys.argv[2],"exact canonical --offset")
 OFFSET=int(sys.argv[2]);need(0<=OFFSET<4194304 and OFFSET%32768==0,"bounded chunk offset")
 need(1<=len(SPECS)<=8 and len({x["path"] for x in SPECS})==len(SPECS) and
      sum(x["bytes"] for x in SPECS)<=4194304,"finite exact artifact set")
 for name,kind,soft_cap,hard_cap in (
  ("AS",resource.RLIMIT_AS,67108864,67108864),("CPU",resource.RLIMIT_CPU,4,5),
  ("NOFILE",resource.RLIMIT_NOFILE,32,32),("FSIZE",resource.RLIMIT_FSIZE,0,0),("CORE",resource.RLIMIT_CORE,0,0)):
  before=resource.getrlimit(kind)
  hard=hard_cap if before[1]==resource.RLIM_INFINITY else min(before[1],hard_cap)
  soft=min(soft_cap if before[0]==resource.RLIM_INFINITY else min(before[0],soft_cap),hard)
  resource.setrlimit(kind,(soft,hard));actual=resource.getrlimit(kind)
  need(actual==(soft,hard),"exact nonraising resource limit")
  LIMITS.append({"name":name,"before":list(before),"applied":list(actual)})
 OLD_HANDLER=signal.getsignal(signal.SIGALRM)
 need(signal.getitimer(signal.ITIMER_REAL)==(0.0,0.0),"no borrowed alarm replacement")
 signal.signal(signal.SIGALRM,alarm);TIMER_INSTALLED=True
 signal.setitimer(signal.ITIMER_REAL,max(.000001,10-(time.monotonic()-START)))
 for spec in SPECS:read_one(spec)
 check_time()
except BaseException as exc:
 ERROR={"type":type(exc).__name__,"message":str(exc)[:800]}
finally:
 previous=signal.pthread_sigmask(signal.SIG_BLOCK,STOP)
 try:
  for row in reversed(HANDLES):
   if row is not None and row[0] is not None and not row[2]:
    try:release(row[0])
    except BaseException:pass
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,previous)
 if TIMER_INSTALLED:
  try:signal.setitimer(signal.ITIMER_REAL,0)
  except BaseException as exc:RESTORE_ERRORS.append("cancel: "+type(exc).__name__)
  try:signal.signal(signal.SIGALRM,OLD_HANDLER)
  except BaseException as exc:RESTORE_ERRORS.append("restore: "+type(exc).__name__)
closed=not FD_FAILED and not CLOSE_ERRORS and all(row is None for row in HANDLES)
result={"schema":"pinkha-exact-any904-artifact-capture-chunk-v1","status":"FAIL",
 "specificationSHA256":SPEC_SHA,"files":len(FILES),"payloadBytesRead":READ_BYTES,
 "readRequestedBytes":READ_REQUESTED,"readCalls":READ_CALLS,"allOwnedDescriptorsClosed":closed,
 "cleanupErrors":CLOSE_ERRORS,"alarmRestorationErrors":RESTORE_ERRORS,"resourceLimits":LIMITS,
 "ancestorBindings":PARENTS,"error":ERROR,"targetWrites":0,"children":0,
 "GNUCommands":0,"GoQueries":0,"testEvents":0,"lifetimeRSSKiBBefore":INITIAL_RSS,
 "lifetimeRSSKiBAfter":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
 "rssScope":"Inherited process lifetime high-water mark, not a fresh-worker peak."}
exit_code=1
if ERROR is None and closed and not RESTORE_ERRORS and len(FILES)==len(SPECS):
 try:
  check_time()
  raw=json.dumps({"schema":"pinkha-exact-artifact-capture-payload-v1","files":FILES},
                 sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
  need(len(raw)<=8388608,"finite complete captured result")
  compressor=zlib.compressobj(6,zlib.DEFLATED,-15)
  compressed=b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x00\xff"+compressor.compress(raw)+compressor.flush()+struct.pack("<II",zlib.crc32(raw)&0xffffffff,len(raw))
  need(0<len(compressed)<=4194304 and OFFSET<len(compressed),"complete finite deterministic gzip and offset")
  chunk=compressed[OFFSET:OFFSET+32768]
  result.update({"status":"CAPTURE_CHUNK","rawBytes":len(raw),"rawSHA256":hashlib.sha256(raw).hexdigest(),
   "gzipBytes":len(compressed),"gzipSHA256":hashlib.sha256(compressed).hexdigest(),"offset":OFFSET,
   "chunkBytes":len(chunk),"chunkSHA256":hashlib.sha256(chunk).hexdigest(),
   "chunkBase64":base64.b64encode(chunk).decode("ascii"),"more":OFFSET+len(chunk)<len(compressed)})
  check_time();exit_code=0
 except BaseException as exc:result["error"]={"type":type(exc).__name__,"message":str(exc)[:800]}
result["seconds"]=time.monotonic()-START
wire=json.dumps(result,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode("ascii")
need(len(wire)<=65536,"finite original stdout")
sys.stdout.buffer.write(wire+b"\n");sys.stdout.buffer.flush()
check_time()
raise SystemExit(exit_code)
