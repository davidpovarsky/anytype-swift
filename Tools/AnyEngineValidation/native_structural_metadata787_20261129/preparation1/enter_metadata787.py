#!/usr/bin/python3
"""Same-PID exact-installed SDK787 metadata entry; no source writes or child."""
import hashlib,json,os,signal,stat,sys,time
from pathlib import Path
PREP=Path("/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1")
SOURCE=PREP/"qualify_metadata787.py"
OUTPUT=Path("/var/lib/pinkha-w1-structural-replay787-20261129-metadata1")
PARENT_OWNER=[2049,83657,16877,0,0]
INSTALLATION_STDOUT_RAW="{\"allocatedBytes\": 1085440, \"childrenStarted\": 0, \"created\": [\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1\", \"/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1/qualify_metadata787.py\", \"/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1/source-packet.json\"], \"executionNamespaceAbsent\": true, \"files\": [{\"bytes\": 42537, \"gitBlob\": \"350557160d17757a18a468146173c3556ee7ea47\", \"identity\": [2049, 2894338, 33152, 0, 0, 1, 42537, 88, 1795914852289025665, 1795914852289025665, 1795914852289025665], \"path\": \"/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1/qualify_metadata787.py\", \"sha256\": \"9cee9275495f0128365e42d5970b1d2d5173029c96fe4f7c9c168af0ea5ded3b\"}, {\"bytes\": 1035015, \"gitBlob\": \"d5a6ef0c74b2c2c7a1a5cafb4013164d992cb17e\", \"identity\": [2049, 2894339, 33152, 0, 0, 1, 1035015, 2024, 1795914852292025684, 1795914852292025684, 1795914852292025684], \"path\": \"/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1/source-packet.json\", \"sha256\": \"f613d75b1da9c6131392c7b6654b0f9ede2cb196c55ec776f738cfb037a9ca9d\"}], \"parseOnlySourceCount\": 3, \"resourcesAfter\": {\"MemAvailableBytes\": 3812732928, \"developmentFreeBytesObservedOnly\": 1687977984, \"rootFreeBytes\": 1925492736}, \"resourcesBefore\": {\"MemAvailableBytes\": 3809292288, \"developmentFreeBytesObservedOnly\": 1687977984, \"rootFreeBytes\": 1926578176}, \"root\": \"/var/lib/pinkha-w1-structural-replay787-20261129-metadata-preparation1\", \"rootOwner\": [2049, 2894337, 16832, 0, 0], \"schema\": \"pinkha-sdk787-exact-source-installation-v1\", \"seconds\": 0.06496825069189072, \"sourceExecuted\": false, \"sourceImported\": false, \"status\": \"PASS_SOURCE_INSTALLATION_ONLY\"}"
INSTALLATION_STDOUT_SHA="a01d573df6af11980a4a8633f94c5271d9c617c8017db953fc76fcc3c1805ae5"
ISOLATION_MARKER="--pinkha-sdk787-metadata-isolated-entry"
META=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_blocks","st_atime_ns","st_mtime_ns","st_ctime_ns")
DIR=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
FILE=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK
SIGNALS={signal.SIGTERM,signal.SIGINT,signal.SIGALRM,signal.SIGXCPU}
def require(value,message):
 if not value:raise RuntimeError(message)
def full(st):return [getattr(st,key) for key in META]
def owner(st):return [st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid]
def main():
 require(sys.flags.optimize==0 and os.geteuid()==0 and os.uname().nodename=="torah-social" and os.getcwd()=="/mnt/development/projects","unoptimized root entry on exact host/cwd")
 args=list(sys.argv[1:]);require(args in ([],[ISOLATION_MARKER]),"no controller CLI arguments or extra bootstrap token")
 if sys.flags.isolated!=1 or sys.flags.dont_write_bytecode!=1:
  require(args==[] and type(__file__) is str and os.path.isabs(__file__) and os.path.isabs(sys.executable),"one same-PID isolation bootstrap")
  os.execv(sys.executable,[sys.executable,"-I","-B",__file__,ISOLATION_MARKER])
  raise RuntimeError("same-PID bootstrap unexpectedly returned")
 require(sys.flags.isolated==1 and sys.flags.dont_write_bytecode==1,"isolated no-bytecode entry")
 require(hashlib.sha256(INSTALLATION_STDOUT_RAW.encode("utf-8")).hexdigest()==INSTALLATION_STDOUT_SHA,"exact original source-installation stdout")
 installed=json.loads(INSTALLATION_STDOUT_RAW)
 require(installed["schema"]=="pinkha-sdk787-exact-source-installation-v1" and installed["status"]=="PASS_SOURCE_INSTALLATION_ONLY" and installed["root"]==str(PREP) and installed["sourceImported"] is False and installed["sourceExecuted"] is False and installed["childrenStarted"]==0 and installed["executionNamespaceAbsent"] is True,"actual source-only installation prerequisite")
 expected=[
  {"path":str(SOURCE),"bytes":42537,"sha256":"9cee9275495f0128365e42d5970b1d2d5173029c96fe4f7c9c168af0ea5ded3b","gitBlob":"350557160d17757a18a468146173c3556ee7ea47"},
  {"path":str(PREP/"source-packet.json"),"bytes":1035015,"sha256":"f613d75b1da9c6131392c7b6654b0f9ede2cb196c55ec776f738cfb037a9ca9d","gitBlob":"d5a6ef0c74b2c2c7a1a5cafb4013164d992cb17e"}]
 require(len(installed["files"])==2 and [{k:r[k] for k in ("path","bytes","sha256","gitBlob")} for r in installed["files"]]==expected,"two exact installed source bodies")
 require(not os.path.lexists(OUTPUT),"fresh execution namespace")
 began,pid=time.monotonic(),os.getpid()
 descriptors=[];ancestors=[];raw_controller=None
 def check():
  require(time.monotonic()-began<10 and len(descriptors)<=16,"bounded entry time/descriptors")
 def opened(name,flags,parent=None):
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
  try:
   check();require(len(descriptors)<16,"descriptor budget before open")
   fd=os.open(name,flags) if parent is None else os.open(name,flags,dir_fd=parent)
   try:descriptors.append(fd)
   except BaseException:os.close(fd);raise
   return fd
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 try:
  fd=opened("/",DIR);ancestors.append((fd,None,"/",owner(os.fstat(fd))))
  for part in PREP.parts[1:]:
   check();parent=fd;before=os.stat(part,dir_fd=parent,follow_symlinks=False)
   require(stat.S_ISDIR(before.st_mode),"physical directory ancestor")
   fd=opened(part,DIR,parent)
   require(owner(os.fstat(fd))==owner(before),"same opened directory ancestor")
   ancestors.append((fd,parent,part,owner(before)))
  parent=fd
  require(owner(os.fstat(parent))==installed["rootOwner"] and ancestors[-2][3]==PARENT_OWNER,"actual installed preparation and fixed parent owners")
  for declared,observed in zip(expected,installed["files"]):
   check();name=Path(declared["path"]).name
   before=os.stat(name,dir_fd=parent,follow_symlinks=False)
   require(full(before)==observed["identity"] and stat.S_ISREG(before.st_mode) and before.st_dev==2049 and before.st_nlink==1 and before.st_uid==before.st_gid==0 and stat.S_IMODE(before.st_mode)==0o600,"exact installed full11 source identity")
   fd=opened(name,FILE,parent);require(full(os.fstat(fd))==observed["identity"],"same opened source identity")
   raw=bytearray()
   while len(raw)<=declared["bytes"]:
    check();part=os.read(fd,min(65536,declared["bytes"]+1-len(raw)))
    if not part:break
    raw.extend(part)
   require(len(raw)==declared["bytes"] and hashlib.sha256(raw).hexdigest()==declared["sha256"] and hashlib.sha1(b"blob "+str(len(raw)).encode("ascii")+b"\0"+raw).hexdigest()==declared["gitBlob"],"complete installed source bytes/SHA/Git")
   require(full(os.fstat(fd))==observed["identity"]==full(os.stat(name,dir_fd=parent,follow_symlinks=False)),"same full11 source through NOATIME read")
   if name==SOURCE.name:raw_controller=bytes(raw)
  for directory_fd,parent_fd,part,wanted in reversed(ancestors):
   current=os.stat("/",follow_symlinks=False) if parent_fd is None else os.stat(part,dir_fd=parent_fd,follow_symlinks=False)
   require(owner(os.fstat(directory_fd))==wanted==owner(current),"all source ancestors unchanged")
  require(not os.path.lexists(OUTPUT),"execution namespace still fresh")
  check()
 finally:
  mask=signal.pthread_sigmask(signal.SIG_BLOCK,SIGNALS)
  try:
   while descriptors:os.close(descriptors.pop())
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,mask)
 require(not descriptors and raw_controller is not None and os.getpid()==pid and list(sys.argv[1:])==args,"same entry process and closed descriptors")
 sys.dont_write_bytecode=True
 sys.argv=[str(SOURCE)]
 namespace={"__name__":"__main__","__file__":str(SOURCE),"__package__":None,"__cached__":None}
 # The exact controller owns all metadata writes, groups, resource gates and final stdout.
 # Its original exception/exit status propagates; this entry emits no success/preamble.
 exec(compile(raw_controller,str(SOURCE),"exec",dont_inherit=True,optimize=0),namespace)
if __name__=="__main__":main()
