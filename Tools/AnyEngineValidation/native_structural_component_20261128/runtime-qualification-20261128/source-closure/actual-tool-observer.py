import os,stat,hashlib,json,time,resource
resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728));resource.setrlimit(resource.RLIMIT_CPU,(10,10))
start=time.monotonic();path="/mnt/development/toolchains/go1.27.4/go/pkg/tool/linux_arm64"
flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
fd=os.open(path,flags)
def ident(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def need(b,msg):
 if not b:raise RuntimeError(msg)
try:
 before=os.fstat(fd);names=[]
 with os.scandir(fd) as entries:
  for e in entries:
   need(len(names)<32,"tool directory32-entry bound");names.append(e.name)
 metadata=[]
 for name in sorted(names):
  s=os.stat(name,dir_fd=fd,follow_symlinks=False);need(stat.S_ISREG(s.st_mode) and s.st_nlink==1,"ordinary independent tool")
  metadata.append((name,s))
 need(sum(s.st_size for name,s in metadata)<=134217728,"128MiB tool cohort")
 rows=[]
 for name,s in metadata:
  need(time.monotonic()-start<10,"deadline")
  f=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd)
  try:
   need(ident(os.fstat(f))==ident(s),"opened tool");h=hashlib.sha256();n=0
   while n<=s.st_size:
    b=os.read(f,min(65536,s.st_size+1-n))
    if not b:break
    n+=len(b);h.update(b)
   need(n==s.st_size and ident(os.fstat(f))==ident(s),"stable whole tool")
  finally:os.close(f)
  need(ident(os.stat(name,dir_fd=fd,follow_symlinks=False))==ident(s),"named tool stable")
  rows.append({"name":name,"path":path+"/"+name,"bytes":s.st_size,"sha256":h.hexdigest(),"identityExact":ident(s)})
 need(ident(os.fstat(fd))==ident(before),"tool directory noatime stability")
finally:os.close(fd)
print(json.dumps({"status":"PASS_EXACT_LOCAL_TOOL_DIRECTORY_READ_ONLY","path":path,"directoryIdentityExact":ident(before),"tools":rows,"priorInputsNamespacePresent":os.path.lexists("/var/lib/pinkha-w1-structural-component-20261128-inputs1"),"children":0,"writes":0,"seconds":time.monotonic()-start},sort_keys=True))
