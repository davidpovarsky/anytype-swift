exec /usr/bin/python3 -I -B - <<'PINKHA_POSTCLOSURE2_BOOTSTRAP'
import sys
sys.dont_write_bytecode=True
import os,stat,hashlib,time,signal,resource
P="/var/lib/sentinelx/uploads/pinkha-w1-causal6-postclosure-20261129-transfer2/install_causal6_postclosure2.py"
N=569514
SHA="8cb5c1dc32f70062c64d9aad0a7aba741204d25dac923541707a2f01f23aa3ca"
GIT="5b16c25f202828ab9bece3211c819c0f8438121f"
OWNERS=[["2049","83656","16877","0","0"],["2049","83657","16877","0","0"],["2049","2884912","16877","995","986"],["2049","2884913","16877","995","986"],["2049","2902213","16877","0","0"]]
SOURCE_META=["2049","2904636","33188","0","0","1","569514","1120","1795955006971248806","1795955006971862169","1795955006971862169"]
PARENT_META=["2049","2902213","16877","0","0","2","4096","8","1795955006968248788","1795955006971862169","1795955006971862169"]
START=time.monotonic()
FDS=[]
LINKS=[]
def need(ok,message):
 if not ok: raise RuntimeError("native56 installer source bootstrap: "+message)
def check(): need(time.monotonic()-START<10,"ten-second bound")
def ident(s):
 return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def alarm(n,f): raise TimeoutError("installer bootstrap10s")
need(sys.flags.isolated==1 and sys.dont_write_bytecode and sys.flags.optimize==0 and len(sys.argv)==1,"isolated unchanged Python")
need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==os.getgid()==os.getegid()==0,"authorized Root Oracle")
resource.setrlimit(resource.RLIMIT_AS,(268435456,4294967296))
resource.setrlimit(resource.RLIMIT_CPU,(30,40))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
try:
 d=os.open("/",flags);FDS.append(d)
 root=ident(os.fstat(d));need(root[:5]==["2049","2","16877","0","0"],"ROOT owner")
 need(len(OWNERS)==len(P.split("/")[1:-1]),"complete observed ancestor identities")
 for part,expected in zip(P.split("/")[1:-1],OWNERS):
  check();before=ident(os.stat(part,dir_fd=d,follow_symlinks=False))
  need(stat.S_ISDIR(int(before[2])) and before[:5]==expected,"exact observed physical ancestor owner")
  q=os.open(part,flags,dir_fd=d);FDS.append(q)
  need(ident(os.fstat(q))==before and ident(os.stat(part,dir_fd=d,follow_symlinks=False))==before,"ancestor before/open/path")
  LINKS.append((d,part,q,before));d=q
 name=P.rsplit("/",1)[1]
 before=ident(os.stat(name,dir_fd=d,follow_symlinks=False))
 need(before==SOURCE_META and before[0]=="2049" and before[2:7]==["33188","0","0","1",str(N)],"exact observed root-owned source full11")
 f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK,dir_fd=d);FDS.append(f)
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
 need(ident(os.fstat(FDS[0]))[:5]==root[:5] and ident(os.lstat("/"))[:5]==root[:5],"ROOT final owner")
 code=compile(raw,P,"exec",dont_inherit=True,optimize=0)
 check()
finally:
 while FDS:os.close(FDS.pop())
check()
signal.setitimer(signal.ITIMER_REAL,0)
signal.signal(signal.SIGALRM,signal.SIG_DFL)
sys.argv=["/var/lib/sentinelx/uploads/pinkha-w1-causal6-postclosure-20261129-transfer2/install_causal6_postclosure2.py","--source-bytes","569514","--source-sha256","8cb5c1dc32f70062c64d9aad0a7aba741204d25dac923541707a2f01f23aa3ca","--source-git-blob","5b16c25f202828ab9bece3211c819c0f8438121f"]
exec(code,{"__name__":"__main__","__file__":P,"__builtins__":__builtins__})

PINKHA_POSTCLOSURE2_BOOTSTRAP
