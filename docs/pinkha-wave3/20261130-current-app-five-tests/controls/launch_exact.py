import hashlib,json,os,pathlib,stat
p=pathlib.Path("/Users/m1/sentinelx/uploads/pinkha-current-app-input-boundary-five-20261129-transport1/control.original.py")
assert p.resolve(strict=True)==p and not p.is_symlink()
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
try:
    before=os.fstat(fd)
    assert stat.S_ISREG(before.st_mode) and before.st_uid==501 and before.st_gid==20 and before.st_nlink==1 and before.st_size==2724440 and stat.S_IMODE(before.st_mode)&0o022==0
    with os.fdopen(fd,"rb",closefd=False) as f:
        raw=f.read(2724441)
    after=os.fstat(fd)
    named=p.lstat()
    keys=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
    assert all(getattr(before,k)==getattr(after,k)==getattr(named,k) for k in keys)
    assert len(raw)==2724440 and hashlib.sha256(raw).hexdigest()=="daf03b9beeaab6d5cd06b4bf5b06df14da9c51f776788db40b79ac909a0c6c33"
    v=os.statvfs("/System/Volumes/Data")
    free=v.f_bavail*v.f_frsize
    print(json.dumps({"phase":"WHOLE_UPLOADED_CONTROL_VERIFIED_BEFORE_SINGLE_EXEC","path":str(p),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"metadata":{k:getattr(named,k) for k in keys},"allocatedBytes":named.st_blocks*512,"freeBytes":free,"sameProcessExec":True}),flush=True)
    assert free>=2298478592
finally:
    os.close(fd)
os.execv("/opt/homebrew/opt/python@3.12/bin/python3.12",["/opt/homebrew/opt/python@3.12/bin/python3.12","-B",str(p)])
