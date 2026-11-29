import os,stat,json,hashlib,time,resource,signal
resource.setrlimit(resource.RLIMIT_AS,(128<<20,128<<20))
resource.setrlimit(resource.RLIMIT_CPU,(5,6))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
signal.alarm(15)
def meta(s):
 return [str(s.st_dev),str(s.st_ino),str(s.st_mode),str(s.st_uid),str(s.st_gid),str(s.st_nlink),str(s.st_size),str(s.st_blocks),str(s.st_atime_ns),str(s.st_mtime_ns),str(s.st_ctime_ns)]
start=time.time_ns(); opened=[]; result={'schema':'pinkha-gofmt-tool-identity-observation-v1','started_ns':str(start),'payload_outputs':0,'child_processes':0,'execution_admission':False}
try:
 path="/mnt/development/toolchains/go1.27.4/go/bin/gofmt"; parts=path.strip('/').split('/'); current='/'
 fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME);opened.append(fd); observed=[('/',meta(os.fstat(fd)),fd)]
 for name in parts[:-1]:
  before=os.stat(name,dir_fd=fd,follow_symlinks=False)
  if not stat.S_ISDIR(before.st_mode):raise RuntimeError('non-directory ancestor')
  child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd);opened.append(child)
  if meta(before)!=meta(os.fstat(child)):raise RuntimeError('ancestor identity changed')
  fd=child;current=os.path.join(current,name);observed.append((current,meta(before),child))
 before=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
 if not stat.S_ISREG(before.st_mode) or before.st_nlink!=1 or before.st_size<=0 or before.st_size>16<<20 or not before.st_mode&0o111:raise RuntimeError('tool type or bound')
 tool=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd);opened.append(tool)
 if meta(before)!=meta(os.fstat(tool)):raise RuntimeError('tool identity changed')
 h=hashlib.sha256();n=0;header=b''
 while True:
  block=os.read(tool,1<<20)
  if not block:break
  if not header:header=block[:20]
  n+=len(block)
  if n>16<<20:raise RuntimeError('tool grew above bound')
  h.update(block)
 if n!=before.st_size or meta(before)!=meta(os.fstat(tool)) or meta(before)!=meta(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)):raise RuntimeError('tool changed during observation')
 if header[:4]!=b'\x7fELF':raise RuntimeError('not ELF tool')
 for p,m,f in observed:
  if m!=meta(os.fstat(f)) or m!=meta(os.stat(p,follow_symlinks=False)):raise RuntimeError('ancestor changed at final observation')
 result.update(status='COMPLETED_TOOL_IDENTITY_NOT_EXECUTION_ADMISSION',path=path,bytes=n,sha256=h.hexdigest(),elf_header_hex=header.hex(),metadata=meta(before),ancestors=[{'path':p,'metadata':m} for p,m,f in observed],full_metadata_unchanged=True)
except Exception as e:
 result.update(status='REFUSED_TOOL_IDENTITY_OBSERVATION',error=type(e).__name__+': '+str(e))
finally:
 for f in reversed(opened):os.close(f)
 result['finished_ns']=str(time.time_ns())
 print(json.dumps(result,separators=(',',':')),flush=True)
if result['status']!='COMPLETED_TOOL_IDENTITY_NOT_EXECUTION_ADMISSION':raise SystemExit(1)
