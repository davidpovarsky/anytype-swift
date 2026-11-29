import sys
sys.dont_write_bytecode=True
import os,stat,json,time,signal,resource
P="/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-work/work"
PIN={"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127":["2064","185098","17856","0","1002"],"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-work":["2064","185103","16832","0","0"]}
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(24,24))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
START=time.monotonic()
FDS=[]
ROWS=[]
def need(v,s):
 if not v:raise RuntimeError(s)
def full(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def check():need(time.monotonic()-START<5,"five-second bound")
def alarm(n,f):raise TimeoutError("five-second bound")
signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,5)
R={"schema":"pinkha-retained-native10-exact-overlay-work-metadata-v1","path":P,"status":"FAIL","payloadBytesRead":0,"directoriesListed":0,"children":0,"targetWrites":0,"xattrsRead":0}
try:
 need(os.uname().nodename=="torah-social" and os.getuid()==os.geteuid()==0,"fixed Oracle root")
 flags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 d=os.open("/",flags);FDS.append(d)
 need(full(os.fstat(d))[:5]==["2049","2","16877","0","0"],"ROOT")
 path=""
 for part in P.split("/")[1:]:
  check()
  before=full(os.stat(part,dir_fd=d,follow_symlinks=False))
  need(stat.S_ISDIR(int(before[2])),"ordinary physical directory")
  q=os.open(part,flags,dir_fd=d);FDS.append(q)
  need(full(os.fstat(q))==before and full(os.stat(part,dir_fd=d,follow_symlinks=False))==before,"before/open/path exact")
  path+="/"+part
  if path in PIN:need(before[:5]==PIN[path],"retained ancestor identity")
  ROWS.append({"path":path,"fullMetadata11":before})
  d=q
 for i,row in enumerate(ROWS):
  check()
  need(full(os.fstat(FDS[i+1]))==row["fullMetadata11"] and full(os.stat(row["path"].rsplit("/",1)[1],dir_fd=FDS[i],follow_symlinks=False))==row["fullMetadata11"],"final named descriptor full11")
 R.update(status="OBSERVED_RETAINED_KERNEL_WORK_DIRECTORY_METADATA_ONLY",ancestorsAndLeaf=ROWS,leafPermissionOctal=oct(stat.S_IMODE(int(ROWS[-1]["fullMetadata11"][2]))),allBeforeOpenAfterFinalEqual=True)
except BaseException as e:R["error"]=type(e).__name__+": "+str(e)[:1000]
finally:
 while FDS:os.close(FDS.pop())
R["allOwnedDescriptorsClosed"]=True
R["seconds"]=time.monotonic()-START
raw=json.dumps(R,sort_keys=True,separators=(",",":"))+"\n"
need(len(raw.encode())<=16384,"output bound");check();sys.stdout.write(raw);sys.stdout.flush();check()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if R["status"]=="OBSERVED_RETAINED_KERNEL_WORK_DIRECTORY_METADATA_ONLY" else 1)
