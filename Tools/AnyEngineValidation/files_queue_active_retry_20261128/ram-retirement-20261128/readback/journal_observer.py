import os,stat,json,hashlib,resource,signal
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(5,5))
def deadline(sig,frame):raise TimeoutError("10 second exact retained journal read")
signal.signal(signal.SIGALRM,deadline);signal.alarm(10)
expected=json.loads("{\"bytes\":5420896,\"events\":13180,\"identityExact\":[\"2049\",\"2887285\",\"33152\",\"0\",\"0\",\"1\",\"5420896\",\"10600\",\"1795885481437803132\",\"1795885509906968298\",\"1795885509906968298\"],\"path\":\"/var/lib/pinkha-w1-files-queue-ram-retirement-20261128-attempt2/journal.jsonl\",\"sha256\":\"7967c94dd055ebe334284d5985a2c4d703de06f16ff0b07b40c70fe1d307e1c8\"}")
def ident(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
fds=[]
try:
    fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC);fds.append(fd)
    parts=expected["path"].split("/")[1:]
    for name in parts[:-1]:
        fd=os.open(name,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(fd)
    before=os.stat(parts[-1],dir_fd=fd,follow_symlinks=False)
    assert ident(before)==expected["identityExact"] and stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==expected["bytes"] and before.st_size<=16777216
    leaf=os.open(parts[-1],os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC,dir_fd=fd);fds.append(leaf)
    assert ident(os.fstat(leaf))==ident(before)
    h=hashlib.sha256();total=0;lines=0;remaining=before.st_size+1
    while remaining:
        data=os.read(leaf,min(65536,remaining))
        if not data:break
        h.update(data);total+=len(data);lines+=data.count(b"\n");remaining-=len(data)
    assert total==expected["bytes"] and h.hexdigest()==expected["sha256"] and lines==expected["events"]==13180
    assert ident(os.fstat(leaf))==ident(before) and ident(os.stat(parts[-1],dir_fd=fd,follow_symlinks=False))==ident(before)
    result={"status":"PASS_COMPLETE_RETAINED_JOURNAL_READ_ONLY","path":expected["path"],"bytes":total,"sha256":h.hexdigest(),"lines":lines,"identityExact":ident(before),"allBytesHashed":True,"identityAndTimesUnchanged":True,"fullJournalRetainedAtOriginalPath":True,"sourceReceiptSHA256":"6c5c021eb70065fe261902bc03fd5235edaca99c8840fc51cd6a2eb4defd239b","effects":0,"children":0}
finally:
    for opened in reversed(fds):os.close(opened)
signal.alarm(0)
print(json.dumps(result,sort_keys=True,separators=(",",":")))
