import os,sys,stat,json,hashlib,base64,time,resource,subprocess,signal,selectors,errno,ctypes,gzip
PACKET_B64 = "__PACKET_B64__"
def meta(s):
 return [str(s.st_dev),str(s.st_ino),str(s.st_mode),str(s.st_uid),str(s.st_gid),str(s.st_nlink),str(s.st_size),str(s.st_blocks),str(s.st_atime_ns),str(s.st_mtime_ns),str(s.st_ctime_ns)]
def sha(b):return hashlib.sha256(b).hexdigest()
def mem_available():
 with open('/proc/meminfo','rb') as f:
  for line in f:
   if line.startswith(b'MemAvailable:'):return int(line.split()[1])*1024
 raise RuntimeError('MemAvailable absent')
def hash_fd(fd,maximum):
 os.lseek(fd,0,os.SEEK_SET);h=hashlib.sha256();n=0
 while True:
  b=os.read(fd,1<<20)
  if not b:break
  n+=len(b)
  if n>maximum:raise RuntimeError('tool read exceeds bound')
  h.update(b)
 return n,h.hexdigest()
resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(20,25))
started=time.monotonic();deadline=started+45;opened=[];active=None;result={'schema':'pinkha-bounded-gofmt-stdin-observation-v1','started_ns':str(time.time_ns()),'status':'PENDING','rows':[],'compiler_invocations':0,'test_invocations':0,'workspace_writes':0,'cache_writes_requested':0,'child_regular_file_size_limit':0,'source_admission':False,'runtime_acceptance':False,'staging':'SentinelX temporary controller only; no target source installation','automatic_retry':False}
libc=ctypes.CDLL(None,use_errno=True)
def child_limits():
 resource.setrlimit(resource.RLIMIT_AS,(4<<30,4<<30))
 resource.setrlimit(resource.RLIMIT_CPU,(2,3))
 resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
 resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 if libc.prctl(1,signal.SIGKILL,0,0,0)!=0:raise OSError(ctypes.get_errno(),'PDEATHSIG')
 if libc.unshare(0x40000000)!=0:raise OSError(ctypes.get_errno(),'new network namespace')
 if libc.prctl(38,1,0,0,0)!=0:raise OSError(ctypes.get_errno(),'NO_NEW_PRIVS')
def group_absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 return False
def close_active(p):
 if p is None:return
 if p.poll() is None:
  try:os.killpg(p.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:p.wait(timeout=1)
  except subprocess.TimeoutExpired:
   try:os.killpg(p.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   p.wait(timeout=1)
 for stream in [p.stdin,p.stdout,p.stderr]:
  if stream is not None and not stream.closed:stream.close()
try:
 packet_raw=base64.b64decode(PACKET_B64,validate=True)
 if len(packet_raw)>1<<20:raise RuntimeError('packet bytes')
 packet=json.loads(packet_raw);result['packet_sha256']=sha(packet_raw)
 if packet.get('schema')!='pinkha-fixed-gofmt-inputs-v1':raise RuntimeError('packet schema')
 files=packet['files']
 if not 1<=len(files)<=40:raise RuntimeError('file count')
 paths=set();inputs=[];total=0
 for row in files:
  path=row['path'];raw=base64.b64decode(row['body_base64'],validate=True)
  if not isinstance(path,str) or not path.endswith('.go') or path in paths or path.startswith('/') or '..' in path.split('/'):raise RuntimeError('source path')
  if len(raw)!=row['bytes'] or sha(raw)!=row['sha256'] or len(raw)>256<<10:raise RuntimeError('source body pin')
  total+=len(raw)
  if total>512<<10:raise RuntimeError('total source bound')
  paths.add(path);inputs.append((row,raw))
 result['input_files']=len(files);result['input_bytes']=total
 ident=packet['tool'];path=ident['path'];parts=path.strip('/').split('/');fd=os.open('/',os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME);opened.append(fd);dirs=[('/',meta(os.fstat(fd)),fd)];current='/'
 for name in parts[:-1]:
  before=os.stat(name,dir_fd=fd,follow_symlinks=False)
  if not stat.S_ISDIR(before.st_mode):raise RuntimeError('tool ancestor type')
  child=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd);opened.append(child)
  if meta(before)!=meta(os.fstat(child)):raise RuntimeError('tool ancestor changed')
  fd=child;current=os.path.join(current,name);dirs.append((current,meta(before),fd))
 before=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
 if meta(before)!=ident['metadata']:raise RuntimeError('tool metadata changed since identity observation')
 tool_fd=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd);opened.append(tool_fd)
 if meta(before)!=meta(os.fstat(tool_fd)):raise RuntimeError('tool open identity')
 count,digest=hash_fd(tool_fd,16<<20)
 if count!=ident['bytes'] or digest!=ident['sha256']:raise RuntimeError('tool hash')
 if mem_available()<512<<20:raise RuntimeError('small-parser memory admission')
 result['tool']={k:ident[k] for k in ['path','bytes','sha256','metadata']}
 result['memory_initial_available']=mem_available()
 result['source_admission']=True
 output_total=0
 for row,raw in inputs:
  if time.monotonic()>=deadline:raise RuntimeError('whole-run deadline')
  if mem_available()<256<<20:raise RuntimeError('small-parser live memory floor')
  command_started=time.monotonic()
  entry={'path':row['path'],'input_git':row['gitBlob'],'input_bytes':len(raw),'input_sha256':sha(raw),'argv':['gofmt','-e'],'started_ns':str(time.time_ns()),'status':'RUNNING'}
  result['rows'].append(entry)
  p=subprocess.Popen(['gofmt','-e'],executable='/proc/self/fd/'+str(tool_fd),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,close_fds=True,pass_fds=(tool_fd,),start_new_session=True,cwd='/',env={'PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','GOMAXPROCS':'1','GOMEMLIMIT':'64MiB'},preexec_fn=child_limits)
  active=p;entry['pid']=p.pid;entry['network_namespace_requested']=True;entry['no_new_privs_requested']=True
  selector=selectors.DefaultSelector();out=bytearray();err=bytearray();sent=0;peak=0
  for stream,label,event in [(p.stdin,'in',selectors.EVENT_WRITE),(p.stdout,'out',selectors.EVENT_READ),(p.stderr,'err',selectors.EVENT_READ)]:
   os.set_blocking(stream.fileno(),False);selector.register(stream,event,label)
  try:
   while selector.get_map():
    if time.monotonic()>=min(deadline,command_started+5):raise RuntimeError('gofmt child deadline')
    if mem_available()<256<<20:raise RuntimeError('small-parser live memory floor')
    try:
     with open('/proc/'+str(p.pid)+'/status','rb') as f:
      for line in f:
       if line.startswith(b'VmRSS:'):peak=max(peak,int(line.split()[1])*1024)
    except FileNotFoundError:pass
    if peak>128<<20:raise RuntimeError('gofmt RSS cap')
    for key,events in selector.select(0.05):
     stream=key.fileobj;label=key.data
     if label=='in':
      try:n=os.write(stream.fileno(),raw[sent:sent+32768])
      except BlockingIOError:continue
      except BrokenPipeError:
       selector.unregister(stream);stream.close();continue
      sent+=n
      if sent==len(raw):selector.unregister(stream);stream.close()
     else:
      try:chunk=os.read(stream.fileno(),32768)
      except BlockingIOError:continue
      if not chunk:selector.unregister(stream);stream.close();continue
      target=out if label=='out' else err
      if len(target)+len(chunk)>(512<<10 if label=='out' else 64<<10):raise RuntimeError('gofmt output cap')
      if output_total+len(chunk)>2<<20:raise RuntimeError('gofmt aggregate output cap')
      target.extend(chunk);output_total+=len(chunk)
   p.wait(timeout=max(0.01,min(1,deadline-time.monotonic())))
   if not group_absent(p.pid):raise RuntimeError('gofmt process group remains')
   entry.update(returncode=p.returncode,input_bytes_sent=sent,stdout_bytes=len(out),stdout_sha256=sha(out),stdout_base64=base64.b64encode(out).decode(),stderr_bytes=len(err),stderr_sha256=sha(err),stderr_base64=base64.b64encode(err).decode(),peak_sampled_direct_child_rss=peak,direct_child_reaped=True,process_group_absent=True,finished_ns=str(time.time_ns()),duration_seconds=time.monotonic()-command_started,status='PARSED_AND_FORMATTED_NOT_COMPILED' if p.returncode==0 and sent==len(raw) and not err else 'PARSER_REFUSED')
   if entry['status']!='PARSED_AND_FORMATTED_NOT_COMPILED':raise RuntimeError('source parser refused')
  finally:
   selector.close();close_active(p)
   entry.setdefault('returncode',p.returncode);entry.setdefault('input_bytes_sent',sent);entry.setdefault('stdout_bytes',len(out));entry.setdefault('stdout_sha256',sha(out));entry.setdefault('stdout_base64',base64.b64encode(out).decode());entry.setdefault('stderr_bytes',len(err));entry.setdefault('stderr_sha256',sha(err));entry.setdefault('stderr_base64',base64.b64encode(err).decode());entry.setdefault('peak_sampled_direct_child_rss',peak);entry.setdefault('direct_child_reaped',p.poll() is not None);entry.setdefault('process_group_absent',group_absent(p.pid));active=None
 after=meta(os.fstat(tool_fd));named=meta(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False));original=meta(before)
 if after!=named or any(after[i]!=original[i] for i in range(11) if i!=8):raise RuntimeError('executed tool identity changed')
 for name,m,directory in dirs:
  if meta(os.fstat(directory))!=m or meta(os.stat(name,follow_symlinks=False))!=m:raise RuntimeError('tool ancestor changed at final')
 result['tool_metadata_after']=after;result['tool_atime_only_difference_permitted']=True;result['tool_ancestors_unchanged']=True;result['output_bytes']=output_total;result['status']='PASS_SYNTAX_FORMAT_ONLY_NO_COMPILER_OR_TEST'
except Exception as exc:
 result['status']='FAIL_SYNTAX_OBSERVATION';result['error']=type(exc).__name__+': '+str(exc)
finally:
 close_active(active)
 for f in reversed(opened):os.close(f)
 result['finished_ns']=str(time.time_ns());result['duration_seconds']=time.monotonic()-started
 body=json.dumps(result,ensure_ascii=False,separators=(',',':')).encode()
 if len(body)>4<<20:raise RuntimeError('result bound')
 frame={'schema':'pinkha-gzip-json-wire-v1','decoded_bytes':len(body),'decoded_sha256':sha(body),'gzip_base64':base64.b64encode(gzip.compress(body,mtime=0)).decode()}
 print(json.dumps(frame,separators=(',',':')),flush=True)
if result['status']!='PASS_SYNTAX_FORMAT_ONLY_NO_COMPILER_OR_TEST':raise SystemExit(1)
