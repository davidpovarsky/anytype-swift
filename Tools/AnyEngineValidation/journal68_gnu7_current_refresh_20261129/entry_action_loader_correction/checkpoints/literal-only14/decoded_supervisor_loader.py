import hashlib,os,stat,sys,time
p=sys.argv[1]
assert len(sys.argv)==5 and p=="/var/lib/pinkha-c-journal68-gnu-seam-20261129-preparation7/gnu_boundary_probe.py"
assert sys.flags.isolated==1 and sys.flags.optimize==0 and sys.dont_write_bytecode
d=os.open("/",os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
try:
 for x in p.split("/")[1:-1]:
  n=os.open(x,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d)
  os.close(d);d=n
 f=os.open(p.rsplit("/",1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=d)
 try:
  s=os.fstat(f)
  ident=lambda v:(v.st_dev,v.st_ino,v.st_mode,v.st_uid,v.st_gid,v.st_nlink,v.st_size,v.st_blocks,v.st_atime_ns,v.st_mtime_ns,v.st_ctime_ns)
  assert stat.S_ISREG(s.st_mode) and s.st_uid==s.st_gid==0 and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size==90555
  raw=bytearray()
  while len(raw)<=90555:
   part=os.read(f,min(65536,90556-len(raw)))
   if not part:break
   raw.extend(part)
  assert len(raw)==90555 and hashlib.sha256(raw).hexdigest()=="0468a1573ba13ff0c2324b40f6729df72858a4ef271fd26dabee6a3692cd2a5e"
  assert ident(os.fstat(f))==ident(s)==ident(os.stat(p.rsplit("/",1)[1],dir_fd=d,follow_symlinks=False))
 finally:os.close(f)
finally:os.close(d)
sys.argv=sys.argv[1:]
exec(compile(bytes(raw),p,"exec"),{"__name__":"__main__","__file__":p})
