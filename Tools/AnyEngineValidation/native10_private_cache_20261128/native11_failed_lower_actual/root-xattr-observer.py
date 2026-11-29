import os,stat,time,json,base64,resource,socket
resource.setrlimit(resource.RLIMIT_AS,(128*1024**2,128*1024**2));resource.setrlimit(resource.RLIMIT_CPU,(5,5));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
path='/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper'
want=[2064,185102,16832,0,0];flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
start=time.monotonic();held=[]
def check():
    if time.monotonic()-start>=8:raise RuntimeError('finite single-root xattr observation')
def meta(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
assert socket.gethostname()=='torah-social' and os.geteuid()==0
try:
    fd=os.open('/',flags);held.append((fd,None,'/',meta(os.fstat(fd))[:5]))
    for name in path.strip('/').split('/'):
        check();before=os.stat(name,dir_fd=fd,follow_symlinks=False);assert stat.S_ISDIR(before.st_mode)
        parent=fd;fd=os.open(name,flags,dir_fd=parent);assert meta(os.fstat(fd))[:5]==meta(before)[:5];held.append((fd,parent,name,meta(before)[:5]))
    before=meta(os.fstat(fd));assert before[:5]==want
    names=sorted(os.listxattr(fd));assert len(names)<=16 and sum(len(x.encode()) for x in names)<=4096
    values={}
    for name in names:
        check();value=os.getxattr(fd,name);assert len(value)<=4096;values[name]={'bytes':len(value),'base64':base64.b64encode(value).decode()}
    assert sorted(os.listxattr(fd))==names
    for name,value in values.items():assert base64.b64encode(os.getxattr(fd,name)).decode()==value['base64']
    assert meta(os.fstat(fd))==before==meta(os.stat(path,follow_symlinks=False))
    for d,parent,name,old in held:
        now=os.stat('/',follow_symlinks=False) if parent is None else os.stat(name,dir_fd=parent,follow_symlinks=False)
        assert meta(os.fstat(d))[:5]==old==meta(now)[:5]
    free={}
    for key in ['/', '/mnt/development']:
        s=os.statvfs(key);free[key]=s.f_bavail*s.f_frsize
    check()
    print(json.dumps({'schema':'pinkha-native10-lower-fixed-root-xattr-observation-v1','status':'OBSERVED_NOT_CACHE_ADMISSION','root':path,'metadata':before,'xattrs':values,'wholeRootMetadataAndAncestorIdentityUnchanged':True,'cachePayloadBytesRead':0,'children':0,'processProbe':False,'sourceOrCacheWrites':False,'freeBytes':free,'seconds':time.monotonic()-start},sort_keys=True),flush=True)
finally:
    for d,_,_,_ in reversed(held):os.close(d)
