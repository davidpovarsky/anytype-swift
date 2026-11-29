import os,stat,hashlib,base64,json,time
PATH='/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source/internal/editor/blocks.go'
SIZE=7731;SHA='598969f260645641a9daf5dd482de97b3da8c1609ec5dc584c1150d388b286d5'
START=time.monotonic();held=[];ancestors=[];out={'schema':'pinkha-w1-exact-any-editor-blocks-source-capture-v1','path':PATH,'status':'FAIL','filesWritten':0,'children':0,'cachePayloadBytesRead':0}
D=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
F=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK
def require(v,m):
 if not v:raise RuntimeError(m)
def metadata(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def check():require(time.monotonic()-START<5 and len(held)<24,'bounded single exact source read')
try:
 fd=os.open('/',D);held.append(fd);ancestors.append((fd,None,'/',metadata(os.fstat(fd))[:5]))
 parts=PATH.strip('/').split('/')
 for name in parts[:-1]:
  check();before=os.stat(name,dir_fd=fd,follow_symlinks=False);require(stat.S_ISDIR(before.st_mode),'physical source ancestor')
  parent=fd;fd=os.open(name,D,dir_fd=parent);held.append(fd);require(metadata(os.fstat(fd))[:5]==metadata(before)[:5],'same ancestor identity');ancestors.append((fd,parent,name,metadata(before)[:5]))
 parent=fd;before=os.stat(parts[-1],dir_fd=parent,follow_symlinks=False);m=metadata(before)
 require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and stat.S_IMODE(before.st_mode)==0o600 and before.st_size==SIZE,'exact original private source size/mode/singlelink')
 fd=os.open(parts[-1],F,dir_fd=parent);held.append(fd);require(metadata(os.fstat(fd))==m,'source fd exactfull11')
 data=b''
 while len(data)<=SIZE:
  check();part=os.read(fd,SIZE+1-len(data))
  if not part:break
  data+=part
 require(len(data)==SIZE and hashlib.sha256(data).hexdigest()==SHA,'exact mapped whole original source bytes')
 require(metadata(os.fstat(fd))==m==metadata(os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)),'whole sourcefull11 unchanged')
 for d,p,n,owner in ancestors:
  current=os.stat('/',follow_symlinks=False) if p is None else os.stat(n,dir_fd=p,follow_symlinks=False)
  require(metadata(os.fstat(d))[:5]==owner==metadata(current)[:5],'physical parent descriptors and names stable')
 check()
 out.update(status='PASS_EXACT_SINGLE_SOURCE_CAPTURE_NOT_EXECUTED',bytes=len(data),sha256=SHA,gitBlob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),metadata=m,sourceBase64=base64.b64encode(data).decode(),allFullMetadataAndAncestorsUnchanged=True,elapsedSeconds=time.monotonic()-START)
except BaseException as e:out.update(error={'type':type(e).__name__,'message':str(e)},elapsedSeconds=time.monotonic()-START)
finally:
 for fd in reversed(held):os.close(fd)
encoded=json.dumps(out,sort_keys=True,allow_nan=False);require(len(encoded.encode())<16384,'bounded complete original source capture')
print(encoded,flush=True)
raise SystemExit(0 if out['status'].startswith('PASS_') else 1)
