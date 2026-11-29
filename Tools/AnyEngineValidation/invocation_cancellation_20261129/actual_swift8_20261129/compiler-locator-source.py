import sys
sys.dont_write_bytecode=True
import json,os,shutil,stat,time
began=time.monotonic()
rows=[]
for name in ("swift","swiftc"):
    path=shutil.which(name)
    row={"name":name,"path":path,"compilerExecuted":False}
    if path is not None:
        st=os.lstat(path)
        row["lstat"]=[str(x) for x in (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns)]
        row["symlinkTarget"]=os.readlink(path) if stat.S_ISLNK(st.st_mode) else None
    rows.append(row)
print(json.dumps({"schema":"pinkha-w1-existing-swift-command-locator-v1","host":os.uname().nodename,"machine":os.uname().machine,"rows":rows,"compilerInvocations":0,"children":0,"targetWrites":0,"seconds":time.monotonic()-began},sort_keys=True,separators=(",",":")))
