import os,json,hashlib,base64,time,stat
FILES=[{"path":"/var/lib/pinkha-heart-current-storage17-source-20261129-1/receive_heart_delta.executed.py","bytes":25970,"sha256":"34717ed027af7ee5d1a8618b08a27c91200ed38b9ca52ff32be140ae7f069967"},{"path":"/var/lib/pinkha-heart-current-storage17-source-20261129-1/source-stream.started.json","bytes":812,"sha256":"bb13896dd3ea7c80e4c9e6ef75e1296ae9e7272e456225e5e5a819e5468cd85a"},{"path":"/var/lib/pinkha-heart-current-storage17-source-20261129-1/source-stream.closure.json","bytes":1674,"sha256":"43ed51df47d9ac48dcbeea6b2f16ba24c8189b5df9bde67d29e0d8af3dde764c"}]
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
result={"schema":"pinkha-w1-heart17-transfer-source-closure-capture-v1","rows":[],"payloadBytesRead":0,"children":0,"targetWrites":0}
try:
 for item in FILES:
  fd,lineage=opened(item["path"]);st=os.fstat(fd);before=actual11(st);n=item["bytes"]
  if not stat.S_ISREG(st.st_mode) or st.st_nlink!=1 or st.st_size!=n:raise RuntimeError("original shape")
  chunks=[];total=0
  while total<=n:
   b=os.read(fd,min(8192,n+1-total))
   if not b:break
   chunks.append(b);total+=len(b)
  raw=b"".join(chunks);after=actual11(os.fstat(fd));named=actual11(os.stat(item["path"],follow_symlinks=False))
  if total!=n or hashlib.sha256(raw).hexdigest()!=item["sha256"] or before!=after or after!=named:raise RuntimeError("original bytes or physical identity")
  result["payloadBytesRead"]+=total
  result["rows"].append({"path":item["path"],"bytes":total,"sha256":item["sha256"],"gitBlob":hashlib.sha1(b"blob "+str(total).encode()+b"\0"+raw).hexdigest(),"base64":base64.b64encode(raw).decode(),"metadata11":before})
 result["status"]="PASS_EXACT_TRANSFER_SOURCE_AND_ORIGINAL_CLOSURE"
finally:
 errors=[]
 for fd in reversed(fds):
  try:os.close(fd)
  except OSError as e:errors.append(str(e))
 result["allOwnedFDsClosed"]=not errors;result["closeErrors"]=errors
 print(json.dumps(result,separators=(",",":")),flush=True)
