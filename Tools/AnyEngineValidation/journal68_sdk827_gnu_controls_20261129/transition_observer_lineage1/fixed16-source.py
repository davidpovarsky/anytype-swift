"""One fixed sixteen-link metadata/readlink diagnostic; no file payload or GNU action."""
import sys
sys.dont_write_bytecode=True
import os,stat,json,time,resource,signal,base64
START=time.monotonic()
DEADLINE=START+10
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
ROWS=json.loads("[{\"metadata11\":[\"2049\",\"12\",\"41471\",\"0\",\"0\",\"1\",\"7\",\"0\",\"1795903428448900120\",\"1713791283000000000\",\"1787399920529156026\"],\"path\":\"/bin\",\"targetBase64\":\"dXNyL2Jpbg==\"},{\"metadata11\":[\"2049\",\"1665\",\"41471\",\"0\",\"0\",\"1\",\"7\",\"0\",\"1795903402378748013\",\"1713791283000000000\",\"1787399920624159277\"],\"path\":\"/lib\",\"targetBase64\":\"dXNyL2xpYg==\"},{\"metadata11\":[\"2049\",\"27640\",\"41471\",\"0\",\"0\",\"1\",\"24\",\"0\",\"1795880060543340731\",\"1795561426000000000\",\"1795761442347644183\"],\"path\":\"/usr/bin/aarch64-linux-gnu-ld\",\"targetBase64\":\"YWFyY2g2NC1saW51eC1nbnUtbGQuYmZk\"},{\"metadata11\":[\"2049\",\"27693\",\"41471\",\"0\",\"0\",\"1\",\"20\",\"0\",\"1795880060492340450\",\"1795561426000000000\",\"1795761442597645601\"],\"path\":\"/usr/bin/as\",\"targetBase64\":\"YWFyY2g2NC1saW51eC1nbnUtYXM=\"},{\"metadata11\":[\"2049\",\"28933\",\"41471\",\"0\",\"0\",\"1\",\"20\",\"0\",\"1795880060543340731\",\"1795561426000000000\",\"1795761442597645601\"],\"path\":\"/usr/bin/ld\",\"targetBase64\":\"YWFyY2g2NC1saW51eC1nbnUtbGQ=\"},{\"metadata11\":[\"2049\",\"27307\",\"41471\",\"0\",\"0\",\"1\",\"15\",\"0\",\"1795880060552340781\",\"1795561426000000000\",\"1795761441794641048\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libctf.so.0\",\"targetBase64\":\"bGliY3RmLnNvLjAuMC4w\"},{\"metadata11\":[\"2049\",\"5978\",\"41471\",\"0\",\"0\",\"1\",\"16\",\"0\",\"1795928423398881786\",\"1727872851000000000\",\"1787399920990171805\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libgmp.so.10\",\"targetBase64\":\"bGliZ21wLnNvLjEwLjUuMA==\"},{\"metadata11\":[\"2049\",\"102269\",\"41471\",\"0\",\"0\",\"1\",\"16\",\"0\",\"1795838902989511696\",\"1727872850000000000\",\"1795391110372926177\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libisl.so.23\",\"targetBase64\":\"bGliaXNsLnNvLjIzLjMuMA==\"},{\"metadata11\":[\"2049\",\"6312\",\"41471\",\"0\",\"0\",\"1\",\"20\",\"0\",\"1795916995692866467\",\"1711848366000000000\",\"1787399921065174372\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libjansson.so.4\",\"targetBase64\":\"bGliamFuc3Nvbi5zby40LjE0LjA=\"},{\"metadata11\":[\"2049\",\"102275\",\"41471\",\"0\",\"0\",\"1\",\"15\",\"0\",\"1795838902995511731\",\"1727872851000000000\",\"1795391110466926732\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libmpc.so.3\",\"targetBase64\":\"bGlibXBjLnNvLjMuMy4x\"},{\"metadata11\":[\"2049\",\"6214\",\"41471\",\"0\",\"0\",\"1\",\"16\",\"0\",\"1795942583464592604\",\"1727872852000000000\",\"1787399921048173790\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libmpfr.so.6\",\"targetBase64\":\"bGlibXBmci5zby42LjIuMQ==\"},{\"metadata11\":[\"2049\",\"102258\",\"41471\",\"0\",\"0\",\"1\",\"14\",\"0\",\"1795838903330513683\",\"1793899106000000000\",\"1795391110165924956\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libresolv.so\",\"targetBase64\":\"bGlicmVzb2x2LnNvLjI=\"},{\"metadata11\":[\"2049\",\"29800\",\"41471\",\"0\",\"0\",\"1\",\"18\",\"0\",\"1795880060510340549\",\"1795561426000000000\",\"1795761442808646797\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libsframe.so.1\",\"targetBase64\":\"bGlic2ZyYW1lLnNvLjEuMC4w\"},{\"metadata11\":[\"2049\",\"27124\",\"41471\",\"0\",\"0\",\"1\",\"11\",\"0\",\"1795934018721628262\",\"1792616177000000000\",\"1792823431613970279\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libz.so.1\",\"targetBase64\":\"bGliei5zby4xLjM=\"},{\"metadata11\":[\"2049\",\"4888\",\"41471\",\"0\",\"0\",\"1\",\"16\",\"0\",\"1795903408157781731\",\"1723170802000000000\",\"1787399920899168690\"],\"path\":\"/usr/lib/aarch64-linux-gnu/libzstd.so.1\",\"targetBase64\":\"bGlienN0ZC5zby4xLjUuNQ==\"},{\"metadata11\":[\"2049\",\"137661\",\"41471\",\"0\",\"0\",\"1\",\"39\",\"0\",\"1795932432486359095\",\"1793899106000000000\",\"1794636344956928291\"],\"path\":\"/usr/lib/ld-linux-aarch64.so.1\",\"targetBase64\":\"YWFyY2g2NC1saW51eC1nbnUvbGQtbGludXgtYWFyY2g2NC5zby4x\"}]")
PARENTS=json.loads("{\"/\":[\"2049\",\"2\",\"16877\",\"0\",\"0\"],\"/usr\":[\"2049\",\"1682\",\"16877\",\"0\",\"0\"],\"/usr/bin\":[\"2049\",\"1683\",\"16877\",\"0\",\"0\"],\"/usr/lib\":[\"2049\",\"4177\",\"16877\",\"0\",\"0\"],\"/usr/lib/aarch64-linux-gnu\":[\"2049\",\"4852\",\"16877\",\"0\",\"0\"]}")
SOURCE_PACKET={"gitBlob":"9e7a612a670161b182f800426b565a7eb123c2c3","bytes":38220,"sha256":"3b4b9a5d25a8a03d7646b072b65d308cd62fce8925491f7b77c4261b5f25c76e"}
FAILED_WORKER={"gitBlob":"ac5e7ac5e84c7b7bfef74c1ff871c33d9f7080ce","bytes":132323,"sha256":"92d44318b4c1be75361de36926f61707f13560168b49c1ff7f3965b93d4b329a"}
FDS=set()
PEAK=0
OPS=0
LINK_READS=0
DIRS={}
KEPT=[]
CLEANUP=[]
HANDLED={signal.SIGALRM,signal.SIGTERM,signal.SIGINT}
def need(value,message):
 if not value:raise RuntimeError(message)
def tick():
 global OPS
 OPS+=1
 need(OPS<=4096 and time.monotonic()<DEADLINE,"fixed ten-second/4096-operation diagnostic")
def expired(number,frame):
 raise RuntimeError("bounded diagnostic signal "+str(number))
def meta(s):
 return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def own_open(path,flags,dir_fd=None):
 global PEAK
 tick()
 mask=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
 fd=None
 try:
  need(len(FDS)<12,"finite owned descriptor ledger")
  fd=os.open(path,flags,dir_fd=dir_fd)
  try:FDS.add(fd)
  except BaseException:
   os.close(fd)
   raise
  PEAK=max(PEAK,len(FDS))
  return fd
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
def close(fd):
 mask=signal.pthread_sigmask(signal.SIG_BLOCK,HANDLED)
 try:
  if fd in FDS:
   os.close(fd)
   FDS.remove(fd)
 finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
def close_all():
 for fd in list(FDS):
  try:close(fd)
  except BaseException as e:CLEANUP.append(type(e).__name__+": "+str(e)[:200])
def parent_of(path):
 flags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
 fd=own_open("/",flags)
 root=meta(os.fstat(fd))
 need(root[:5]==PARENTS["/"] and stat.S_ISDIR(int(root[2])),"fixed root owner")
 bindings=[]
 seen=[("/",fd,root)]
 current=""
 parts=path.split("/")[1:]
 need(parts and len(parts)<=8 and all(x not in ("",".","..") for x in parts),"fixed physical leaf components")
 for name in parts[:-1]:
  tick();current+="/"+name
  need(current in PARENTS,"only five fixed ancestor directories")
  before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
  need(stat.S_ISDIR(int(before[2])) and before[:5]==PARENTS[current],"fixed ordinary ancestor owner")
  nxt=own_open(name,flags,dir_fd=fd)
  need(meta(os.fstat(nxt))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"ancestor before/open/name full11")
  bindings.append((fd,name,nxt,before))
  seen.append((current,nxt,before));fd=nxt
 for name,handle,current_row in seen:
  if name in DIRS:need(DIRS[name]==current_row,"same exact current ancestor throughout diagnostic")
  else:DIRS[name]=current_row
 return fd,parts[-1],bindings,seen
def audit_parents(bindings,seen):
 for parent,name,handle,before in bindings:
  tick();need(meta(os.fstat(handle))==before and meta(os.stat(name,dir_fd=parent,follow_symlinks=False))==before,"ancestor final descriptor/name full11")
 for path,handle,before in seen:
  tick();need(meta(os.fstat(handle))==before==DIRS[path],"ancestor final full11")
def same_non_atime(a,b):
 return a[:8]==b[:8] and a[9:]==b[9:]
def leaf_observation(row,read_target):
 global LINK_READS
 tick()
 parent,name,bindings,seen=parent_of(row["path"])
 before=meta(os.stat(name,dir_fd=parent,follow_symlinks=False))
 expected=row["metadata11"]
 need(stat.S_ISLNK(int(before[2])) and before[0]=="2049" and before[3:6]==["0","0","1"],"fixed ordinary owned symlink")
 need(same_non_atime(before,expected),"original non-atime leaf identity unchanged")
 leaf=own_open(name,os.O_PATH|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=parent)
 need(meta(os.fstat(leaf))==before and meta(os.stat(name,dir_fd=parent,follow_symlinks=False))==before,"leaf before/open/name full11")
 result={"path":row["path"],"originalMetadata11":expected,"currentBeforeMetadata11":before}
 if read_target:
  tick();need(LINK_READS<16 and int(before[6])<=4096,"fixed16 target reads and 4096-byte bound")
  target=os.readlink(name,dir_fd=parent);LINK_READS+=1
  target_bytes=os.fsencode(target)
  need(len(target_bytes)==int(before[6]) and len(target_bytes)<=4096 and b"\x00" not in target_bytes,"bounded complete readlink target")
  target64=base64.b64encode(target_bytes).decode("ascii")
  need(target64==row["targetBase64"],"exact original target bytes")
  after=meta(os.fstat(leaf))
  need(meta(os.stat(name,dir_fd=parent,follow_symlinks=False))==after,"after-read descriptor/name full11")
  need(same_non_atime(after,before),"all non-atime fields exact after target read")
  result.update({"targetBase64":target64,"currentAfterReadMetadata11":after,
   "originalToBeforeChangedIndices":[i for i in range(11) if expected[i]!=before[i]],
   "beforeToAfterReadChangedIndices":[i for i in range(11) if before[i]!=after[i]],
   "allOriginalNonAtimeFieldsExact":True,"targetBytesExact":True})
 else:
  need(before==row["currentAfterReadMetadata11"],"recorded post-read full11 remains exact at final pass")
  after=meta(os.fstat(leaf))
  need(after==before and meta(os.stat(name,dir_fd=parent,follow_symlinks=False))==before,"final leaf full11")
  result={"currentFinalMetadata11":before,"postReadToFinalFull11Exact":True}
 audit_parents(bindings,seen)
 close_all()
 need(not FDS and not CLEANUP,"all row-owned descriptors closed")
 return result
for sig in HANDLED:signal.signal(sig,expired)
signal.setitimer(signal.ITIMER_REAL,max(.001,DEADLINE-time.monotonic()))
OUT={"schema":"pinkha-gnu4-fixed16-symlink-observation-v1","status":"FAIL",
 "packetPin":SOURCE_PACKET,"failedWorkerSourcePin":FAILED_WORKER,
 "rows":[],"namespaceRows":[],"payloadBytesRead":0,"children":0,"targetWrites":0,
 "directoryNamesEnumerated":0,"xattrReads":0,"explicitMetadataMutationCalls":0,
 "originalExpectedRowsUnmodified":True,"reuseQualification":False,"runtimeAcceptance":False,
 "atimeCause":"NOT_ESTABLISHED_BY_TIMING","completeFinalPass":False}
try:
 tick()
 need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0,"exact Oracle root")
 need(len(ROWS)==16 and len({x["path"] for x in ROWS})==16 and list(PARENTS)==["/","/usr","/usr/bin","/usr/lib","/usr/lib/aarch64-linux-gnu"],"closed16 leaves and five ancestors")
 for row in ROWS:
  need(set(row)=={"path","metadata11","targetBase64"} and len(row["metadata11"])==11 and all(type(x) is str and x.isdecimal() for x in row["metadata11"]),"closed original decimal-string row")
  observed=leaf_observation(row,True)
  OUT["rows"].append(observed)
 for row,observed in zip(ROWS,OUT["rows"]):
  current=dict(row);current["currentAfterReadMetadata11"]=observed["currentAfterReadMetadata11"]
  observed.update(leaf_observation(current,False))
 OUT["completeFinalPass"]=True
 OUT["status"]="FIXED16_CURRENT_LINK_METADATA_OBSERVED_NO_REUSE_GRANT"
except BaseException as e:
 OUT["error"]={"type":type(e).__name__,"message":str(e)[:1000]}
finally:
 close_all()
OUT["allOwnedDescriptorsClosed"]=not FDS
OUT["cleanupErrors"]=CLEANUP
OUT["namespaceRows"]=[{"path":p,"currentMetadata11":DIRS[p]} for p in sorted(DIRS)]
OUT["readlinkCalls"]=LINK_READS
OUT["operations"]=OPS
OUT["peakOwnedFDs"]=PEAK
OUT["seconds"]=time.monotonic()-START
OUT["realSelfLifetimeMaxRSSBytes"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
ok=OUT["status"]=="FIXED16_CURRENT_LINK_METADATA_OBSERVED_NO_REUSE_GRANT" and not FDS and not CLEANUP and len(OUT["rows"])==16 and LINK_READS==16 and OUT["completeFinalPass"]
if not ok:OUT["status"]="FAIL"
raw=(json.dumps(OUT,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode("ascii")
need(len(raw)<=32768,"complete bounded diagnostic stdout")
if ok:tick()
sys.stdout.buffer.write(raw);sys.stdout.buffer.flush()
need(time.monotonic()<DEADLINE,"post-flush original deadline")
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if ok else 1)
