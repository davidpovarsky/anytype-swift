import os,stat,json,hashlib,resource,signal
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(5,5))
def deadline(sig,frame):raise TimeoutError("10 second exact receipt read")
signal.signal(signal.SIGALRM,deadline);signal.alarm(10)
expected=json.loads("{\"bytes\":8824,\"identityExact\":[\"2049\",\"2887289\",\"33152\",\"0\",\"0\",\"1\",\"8824\",\"24\",\"1795885510413971240\",\"1795885510414924325\",\"1795885510414924325\"],\"path\":\"/var/lib/pinkha-w1-files-queue-ram-retirement-20261128-attempt2/receipt.json\",\"sha256\":\"6c5c021eb70065fe261902bc03fd5235edaca99c8840fc51cd6a2eb4defd239b\"}")
def ident(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
fds=[]
try:
    fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC);fds.append(fd)
    parts=expected["path"].split("/")[1:]
    for name in parts[:-1]:
        fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(fd)
    before=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
    assert ident(before)==expected["identityExact"] and stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==expected["bytes"] and before.st_size<=16384
    leaf=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(leaf)
    assert ident(os.fstat(leaf))==ident(before)
    chunks=[];remaining=before.st_size+1
    while remaining:
        data=os.read(leaf,min(16384,remaining))
        if not data:break
        chunks.append(data);remaining-=len(data)
    raw=b"".join(chunks)
    assert len(raw)==expected["bytes"] and hashlib.sha256(raw).hexdigest()==expected["sha256"]
    assert ident(os.fstat(leaf))==ident(before) and ident(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False))==ident(before)
    result={"status":"PASS_EXACT_PUBLIC_RECEIPT_READ_ONLY","path":expected["path"],"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"identityExact":ident(before),"raw":raw.decode("utf-8"),"effects":0,"children":0}
finally:
    for opened in reversed(fds):os.close(opened)
signal.alarm(0)
print(json.dumps(result,sort_keys=True,separators=(",",":")))
