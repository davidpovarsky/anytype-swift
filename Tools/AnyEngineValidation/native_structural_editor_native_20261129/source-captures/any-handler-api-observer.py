import os,stat,hashlib,base64,json,time
ROOT='/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source'
TARGETS=[('internal/editor/handler.go',9440,'0b37d586c59644d146ec0e1587b0b13273b29edd0b20f0852cb3b22a12d53d02'),('internal/editor/api.go',14840,'8e6a1d170e07fe4aee50598f0884353cd10046606ea1996d93e8f765b901cf3d')]
START=time.monotonic()
D=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
F=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC|os.O_NONBLOCK
def require(v,m):
 if not v:raise RuntimeError(m)
def metadata(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def capture(relative,size,sha):
 held=[];ancestors=[];path=ROOT+'/'+relative
 def check():require(time.monotonic()-START<5 and len(held)<24,'finite two-source window')
 try:
  fd=os.open('/',D);held.append(fd);ancestors.append((fd,None,'/',metadata(os.fstat(fd))[:5]))
  parts=path.strip('/').split('/')
  for name in parts[:-1]:
   check();before=os.stat(name,dir_fd=fd,follow_symlinks=False);require(stat.S_ISDIR(before.st_mode),'physical source ancestor')
   parent=fd;fd=os.open(name,D,dir_fd=parent);held.append(fd);require(metadata(os.fstat(fd))[:5]==metadata(before)[:5],'same opened ancestor');ancestors.append((fd,parent,name,metadata(before)[:5]))
  parent=fd;before=os.stat(parts[-1],dir_fd=parent,follow_symlinks=False);m=metadata(before)
  require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and stat.S_IMODE(before.st_mode)==0o600 and before.st_size==size,'exact original private source size mode link')
  fd=os.open(parts[-1],F,dir_fd=parent);held.append(fd);require(metadata(os.fstat(fd))==m,'exact source full11')
  data=b''
  while len(data)<=size:
   check();part=os.read(fd,size+1-len(data))
   if not part:break
   data+=part
  require(len(data)==size and hashlib.sha256(data).hexdigest()==sha,'exact mapped whole source digest')
  require(metadata(os.fstat(fd))==m==metadata(os.stat(parts[-1],dir_fd=parent,follow_symlinks=False)),'full source metadata unchanged')
  for d,p,n,owner in ancestors:
   current=os.stat('/',follow_symlinks=False) if p is None else os.stat(n,dir_fd=p,follow_symlinks=False)
   require(metadata(os.fstat(d))[:5]==owner==metadata(current)[:5],'all source ancestors unchanged')
  check()
  return {'path':path,'relativePath':relative,'bytes':len(data),'sha256':sha,'gitBlob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),'metadata':m,'sourceBase64':base64.b64encode(data).decode(),'allFullMetadataAndAncestorsUnchanged':True}
 finally:
  for fd in reversed(held):os.close(fd)
out={'schema':'pinkha-w1-exact-any-editor-handler-api-capture-v1','status':'FAIL','files':[],'filesWritten':0,'children':0,'cachePayloadBytesRead':0}
try:
 for target in TARGETS:out['files'].append(capture(*target))
 for row in out['files']:require(metadata(os.lstat(row['path']))==row['metadata'],'both original leaf metadata still exact at closure')
 require(sum(row['bytes'] for row in out['files'])==24280,'exact original two-source byte total')
 out.update(status='PASS_EXACT_TWO_SOURCE_CAPTURE_NOT_EXECUTED',elapsedSeconds=time.monotonic()-START)
except BaseException as e:out.update(error={'type':type(e).__name__,'message':str(e)},elapsedSeconds=time.monotonic()-START)
encoded=json.dumps(out,sort_keys=True,allow_nan=False);require(len(encoded.encode())<49152,'bounded complete two-source output')
print(encoded,flush=True)
raise SystemExit(0 if out['status'].startswith('PASS_') else 1)
