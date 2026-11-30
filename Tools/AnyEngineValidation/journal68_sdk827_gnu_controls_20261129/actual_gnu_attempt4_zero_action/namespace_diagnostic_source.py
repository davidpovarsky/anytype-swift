import sys
sys.dont_write_bytecode=True
import os,stat,json,time,resource,signal
ROWS=json.loads("[{\"metadata11\":[\"2049\",\"2\",\"16877\",\"0\",\"0\",\"24\",\"4096\",\"8\",\"1795946849021999087\",\"1795858723017323876\",\"1795858723017323876\"],\"path\":\"/\"},{\"metadata11\":[\"2049\",\"38\",\"16877\",\"0\",\"0\",\"132\",\"12288\",\"24\",\"1795896637082383748\",\"1795761490879919508\",\"1795761490879919508\"],\"path\":\"/etc\"},{\"metadata11\":[\"2049\",\"1668\",\"16877\",\"0\",\"0\",\"3\",\"4096\",\"8\",\"1795872359901719370\",\"1795381952609938289\",\"1795381952609938289\"],\"path\":\"/mnt\"},{\"metadata11\":[\"2064\",\"2\",\"17917\",\"1001\",\"1002\",\"20\",\"4096\",\"8\",\"1795884587770614625\",\"1795776906848091757\",\"1795776906848091757\"],\"path\":\"/mnt/development\"},{\"metadata11\":[\"2064\",\"4718593\",\"17917\",\"1001\",\"1002\",\"4\",\"4096\",\"8\",\"1795884590442630158\",\"1795391244183714286\",\"1795391244183714286\"],\"path\":\"/mnt/development/toolchains\"},{\"metadata11\":[\"2064\",\"4718595\",\"17917\",\"1001\",\"1002\",\"3\",\"4096\",\"8\",\"1795884590444630170\",\"1795390904753709904\",\"1795390909220736411\"],\"path\":\"/mnt/development/toolchains/go1.27.4\"},{\"metadata11\":[\"2064\",\"4718596\",\"17917\",\"1001\",\"1002\",\"10\",\"4096\",\"8\",\"1795884590445630176\",\"1793651780000000000\",\"1795390909220736411\"],\"path\":\"/mnt/development/toolchains/go1.27.4/go\"},{\"metadata11\":[\"2064\",\"4718725\",\"17917\",\"1001\",\"1002\",\"58\",\"4096\",\"8\",\"1795884590450630205\",\"1793651780000000000\",\"1795390909218736399\"],\"path\":\"/mnt/development/toolchains/go1.27.4/go/src\"},{\"metadata11\":[\"2064\",\"4728887\",\"17917\",\"1001\",\"1002\",\"11\",\"12288\",\"24\",\"1795875969112731361\",\"1793651780000000000\",\"1795390909132735889\"],\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/net\"},{\"metadata11\":[\"2064\",\"4729733\",\"17917\",\"1001\",\"1002\",\"14\",\"28672\",\"64\",\"1795875967800723726\",\"1793651780000000000\",\"1795390909128735865\"],\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/runtime\"},{\"metadata11\":[\"2064\",\"4729787\",\"17917\",\"1001\",\"1002\",\"2\",\"4096\",\"8\",\"1795875969926736097\",\"1793651780000000000\",\"1795390909128735865\"],\"path\":\"/mnt/development/toolchains/go1.27.4/go/src/runtime/cgo\"},{\"metadata11\":[\"2049\",\"1682\",\"16877\",\"0\",\"0\",\"12\",\"4096\",\"8\",\"1795901764698181528\",\"1788472945679386376\",\"1788472945679386376\"],\"path\":\"/usr\"},{\"metadata11\":[\"2049\",\"1683\",\"16877\",\"0\",\"0\",\"2\",\"36864\",\"72\",\"1795935247023805985\",\"1795761442614687537\",\"1795761442614687537\"],\"path\":\"/usr/bin\"},{\"metadata11\":[\"2049\",\"2647\",\"16877\",\"0\",\"0\",\"41\",\"4096\",\"8\",\"1795900802612477944\",\"1795675256784231161\",\"1795675256784231161\"],\"path\":\"/usr/include\"},{\"metadata11\":[\"2049\",\"4177\",\"16877\",\"0\",\"0\",\"88\",\"4096\",\"8\",\"1795849503076726760\",\"1795587855035194678\",\"1795587855035194678\"],\"path\":\"/usr/lib\"},{\"metadata11\":[\"2049\",\"4852\",\"16877\",\"0\",\"0\",\"61\",\"69632\",\"144\",\"1795849503074726748\",\"1795761490787918986\",\"1795761490787918986\"],\"path\":\"/usr/lib/aarch64-linux-gnu\"},{\"metadata11\":[\"2049\",\"533265\",\"16877\",\"0\",\"0\",\"3\",\"4096\",\"8\",\"1795901767494197937\",\"1795391112114936452\",\"1795391112114936452\"],\"path\":\"/usr/lib/gcc\"},{\"metadata11\":[\"2049\",\"533266\",\"16877\",\"0\",\"0\",\"3\",\"4096\",\"8\",\"1795916993053850314\",\"1795391112114936452\",\"1795391112114936452\"],\"path\":\"/usr/lib/gcc/aarch64-linux-gnu\"},{\"metadata11\":[\"2049\",\"533267\",\"16877\",\"0\",\"0\",\"4\",\"4096\",\"8\",\"1795916995714866602\",\"1795391115067953869\",\"1795391115067953869\"],\"path\":\"/usr/lib/gcc/aarch64-linux-gnu/13\"},{\"metadata11\":[\"2049\",\"83609\",\"16877\",\"0\",\"0\",\"13\",\"4096\",\"8\",\"1795901787352314470\",\"1795391110555927257\",\"1795391110555927257\"],\"path\":\"/usr/libexec\"},{\"metadata11\":[\"2049\",\"533222\",\"16877\",\"0\",\"0\",\"3\",\"4096\",\"8\",\"1795901787358314505\",\"1795391110555927257\",\"1795391110555927257\"],\"path\":\"/usr/libexec/gcc\"},{\"metadata11\":[\"2049\",\"533223\",\"16877\",\"0\",\"0\",\"3\",\"4096\",\"8\",\"1795901787359314511\",\"1795391110555927257\",\"1795391110555927257\"],\"path\":\"/usr/libexec/gcc/aarch64-linux-gnu\"},{\"metadata11\":[\"2049\",\"533224\",\"16877\",\"0\",\"0\",\"2\",\"4096\",\"8\",\"1795901787359314511\",\"1795391113939947216\",\"1795391113939947216\"],\"path\":\"/usr/libexec/gcc/aarch64-linux-gnu/13\"}]")
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
START=time.monotonic()
FDS=[]
def need(v,s):
 if not v: raise RuntimeError(s)
def check():need(time.monotonic()-START<10,"ten-second finite metadata bound")
def alarm(n,f):raise RuntimeError("ten-second finite metadata bound")
def meta(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,10)
out={"schema":"pinkha-gnu4-exact23-original-namespace-comparison-v1","status":"FAIL","rows":[],"payloadBytesRead":0,"directoryNamesEnumerated":0,"children":0,"targetWrites":0,"originalExpectedMetadataUnmodified":True}
try:
 need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0,"exact Oracle root")
 need(len(ROWS)==23 and len({r["path"] for r in ROWS})==23,"exact23 known original namespace paths")
 for row in ROWS:
  check();path=row["path"];expected=row["metadata11"]
  need(path.startswith("/") and ".." not in path.split("/") and "\\" not in path and len(expected)==11,"fixed physical original namespace")
  flags=os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC
  fd=os.open("/",flags);FDS.append(fd)
  links=[]
  for name in path.split("/")[1:]:
   if not name:continue
   check();before=meta(os.stat(name,dir_fd=fd,follow_symlinks=False))
   need(stat.S_ISDIR(int(before[2])),"ordinary physical namespace")
   nxt=os.open(name,flags,dir_fd=fd);FDS.append(nxt)
   need(meta(os.fstat(nxt))==before and meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==before,"namespace discovery/open/path full11")
   links.append((fd,name,nxt,before));fd=nxt
  current=meta(os.fstat(fd))
  for parent,name,handle,before in links:
   check();need(meta(os.fstat(handle))==before and meta(os.stat(name,dir_fd=parent,follow_symlinks=False))==before,"current namespace metadata stayed unchanged during observation")
  need(meta(os.fstat(fd))==current,"current final full11")
  out["rows"].append({"path":path,"originalFull11":expected,"currentFull11":current,"changedIndices":[i for i in range(11) if expected[i]!=current[i]],"currentDiscoveryOpenFinalExact":True})
  while FDS:os.close(FDS.pop())
 out["status"]="EXACT23_METADATA_OBSERVED_NO_REUSE_GRANT"
except BaseException as e:out["error"]=type(e).__name__+": "+str(e)[:1000]
finally:
 while FDS:os.close(FDS.pop())
out["allOwnedDescriptorsClosed"]=True
out["changedNamespaceCount"]=sum(bool(x["changedIndices"]) for x in out["rows"])
out["seconds"]=time.monotonic()-START
raw=(json.dumps(out,sort_keys=True,separators=(",",":"))+"\n").encode()
need(len(raw)<=32768,"bounded complete original metadata output")
check();sys.stdout.buffer.write(raw);sys.stdout.buffer.flush();check()
signal.setitimer(signal.ITIMER_REAL,0)
raise SystemExit(0 if out["status"]=="EXACT23_METADATA_OBSERVED_NO_REUSE_GRANT" else 1)
