import os,sys,stat,signal,time,json
signal.signal(signal.SIGALRM,lambda *_: (_ for _ in ()).throw(TimeoutError("five-second metadata census")))
signal.alarm(5)
deadline=time.monotonic()+5
base="/mnt/development/projects/git-mirrors/anytype-swift.git/objects"
flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
owned=[]
def opened(path):
    fd=os.open("/",flags); owned.append(fd)
    try:
        for part in path[1:].split("/"):
            if time.monotonic()>=deadline: raise TimeoutError("metadata deadline")
            nxt=os.open(part,flags,dir_fd=fd);owned.append(nxt);os.close(fd);owned.remove(fd);fd=nxt
        return fd
    except BaseException:
        if fd in owned: os.close(fd);owned.remove(fd)
        raise
def meta(st):
    return [str(x) for x in (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns)]
count=0
out={"path":base,"looseFiles":0,"looseLogicalBytes":0,"looseAllocatedBytes":0,"packDirectoryFiles":0,"packLogicalBytes":0,"packAllocatedBytes":0,"metadataEntries":0,"payloadBytesRead":0,"targetWrites":0,"gitConfigOrRefsRead":False}
try:
    root=opened(base);before=meta(os.fstat(root));out["rootMetadata11"]=before
    with os.scandir(root) as entries:
        names=[e.name for e in entries]
    if len(names)>258: raise RuntimeError("object root bound")
    for name in names:
        if name=="info":continue
        if name!="pack" and not(len(name)==2 and all(x in "0123456789abcdef" for x in name)):raise RuntimeError("unexpected object root entry")
        fd=os.open(name,flags,dir_fd=root);owned.append(fd)
        try:
            with os.scandir(fd) as entries:
                for entry in entries:
                    if time.monotonic()>=deadline:raise TimeoutError("metadata deadline")
                    count+=1
                    if count>100000:raise RuntimeError("finite object entries")
                    st=entry.stat(follow_symlinks=False)
                    if not stat.S_ISREG(st.st_mode):raise RuntimeError("nonregular object entry")
                    if name=="pack":
                        out["packDirectoryFiles"]+=1;out["packLogicalBytes"]+=st.st_size;out["packAllocatedBytes"]+=st.st_blocks*512
                    else:
                        if len(entry.name)!=38 or not all(x in "0123456789abcdef" for x in entry.name):raise RuntimeError("noncanonical loose object")
                        out["looseFiles"]+=1;out["looseLogicalBytes"]+=st.st_size;out["looseAllocatedBytes"]+=st.st_blocks*512
        finally:os.close(fd);owned.remove(fd)
    if before!=meta(os.fstat(root)):raise RuntimeError("object root changed")
    out["metadataEntries"]=count;out["status"]="BOUNDED_METADATA_ONLY_COMPLETE"
finally:
    for fd in reversed(owned):os.close(fd)
signal.alarm(0)
out["allOwnedDescriptorsClosed"]=True
print(json.dumps(out,sort_keys=True))