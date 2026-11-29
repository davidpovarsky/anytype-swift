import os,json,hashlib,base64,time
BASE="/var/lib/pinkha-heart-current-storage17-source-20261129-1"
FILES=[("receipt.json",5040,"44c40d63fd1440c29d0f7725463e33377b8cffe696dd1403d18412ff59e6ff58"),("root-review1/review.json",1813,"b5df95caf8152885e803dd5719dd226f8d0cfdbce4e7c053e78d452a1343ff3e")]
fds=[]
def full(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blksize,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def meta(s):
 return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]]
def eleven(s):
 return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]]
def actual11(s):
 return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]]
def own(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def opened(path,directory=False):
 parts=path.split("/")[1:]
 fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC);fds.append(fd)
 lineage=[{"path":"/","owner5":own(os.fstat(fd))}]
 for i,name in enumerate(parts):
  flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
  if i<len(parts)-1 or directory:flags|=os.O_DIRECTORY
  new=os.open(name,flags,dir_fd=fd);fds.append(new);fd=new
  lineage.append({"path":"/"+"/".join(parts[:i+1]),"owner5":own(os.fstat(fd))})
 return fd,lineage
started=time.monotonic(); result={"schema":"pinkha-w1-heart17-current-source-initial-custody-read-v1","rows":[],"directories":[],"payloadBytesRead":0,"children":0,"targetWrites":0}
try:
 for path in ["/var/lib",BASE,BASE+"/heart"]:
  fd,lineage=opened(path,True);before=actual11(os.fstat(fd));named=actual11(os.stat(path,follow_symlinks=False))
  if before!=named:raise RuntimeError("directory identity mismatch")
  result["directories"].append({"path":path,"owner5":own(os.fstat(fd)),"full11":before,"lineage":lineage})
 for rel,n,sha in FILES:
  path=BASE+"/"+rel;fd,lineage=opened(path);st=os.fstat(fd);before=actual11(st)
  if not __import__("stat").S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size!=n:raise RuntimeError("file shape")
  chunks=[];total=0
  while total<=n:
   b=os.read(fd,min(8192,n+1-total))
   if not b:break
   total+=len(b);chunks.append(b)
  raw=b"".join(chunks);after=actual11(os.fstat(fd));named=actual11(os.stat(path,follow_symlinks=False))
  if total!=n or hashlib.sha256(raw).hexdigest()!=sha or before!=after or after!=named:raise RuntimeError("exact body/current identity")
  result["payloadBytesRead"]+=total
  result["rows"].append({"path":path,"bytes":total,"sha256":sha,"gitBlob":hashlib.sha1(b"blob "+str(total).encode()+b"\0"+raw).hexdigest(),"base64":base64.b64encode(raw).decode(),"full11Before":before,"full11After":after,"lineage":lineage})
 for row in result["directories"]:
  if own(os.stat(row["path"],follow_symlinks=False))!=row["owner5"]:raise RuntimeError("directory owner changed")
 result["status"]="PASS"
finally:
 errors=[]
 for fd in reversed(fds):
  try:os.close(fd)
  except OSError as e:errors.append(str(e))
 result["allOwnedFDsClosed"]=not errors;result["closeErrors"]=errors;result["seconds"]=time.monotonic()-started
 print(json.dumps(result,separators=(",",":")),flush=True)
