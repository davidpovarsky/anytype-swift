import os,sys,stat,hashlib
p=sys.argv[1];n=int(sys.argv[2]);h=sys.argv[3]
assert sys.flags.isolated==1 and sys.dont_write_bytecode and 0<n<=131072
assert p=='/mnt/development/projects/evidence/pinkha-c-journal68-sdk827-component-20261129-shm-preparation1/journal_boundary.py'
def ident(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
d=os.open('/',os.O_PATH|os.O_DIRECTORY|os.O_CLOEXEC)
try:
 for part in p.split('/')[1:-1]:
  q=os.open(part,os.O_PATH|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC,dir_fd=d);os.close(d);d=q
 f=os.open(p.rsplit('/',1)[1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=d)
 try:
  m=ident(os.fstat(f));assert m[2:7]==[33152,0,0,1,n]
  a=[];total=0
  while True:
   b=os.read(f,min(65536,n+1-total))
   if not b: break
   total+=len(b);assert total<=n;a.append(b)
  raw=b''.join(a)
  assert len(raw)==n and hashlib.sha256(raw).hexdigest()==h and ident(os.fstat(f))==m
  assert ident(os.stat(p.rsplit('/',1)[1],dir_fd=d,follow_symlinks=False))==m
 finally: os.close(f)
finally: os.close(d)
sys.argv=[p,*sys.argv[4:]]
exec(compile(raw,p,'exec'),{'__name__':'__main__','__file__':p})
