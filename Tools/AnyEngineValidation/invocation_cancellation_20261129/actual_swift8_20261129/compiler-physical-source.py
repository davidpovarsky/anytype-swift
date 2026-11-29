import sys
sys.dont_write_bytecode=True
import json,os,stat,time
start=time.monotonic()
base="/mnt/development/tooling/swiftly/toolchains/6.4.3"
rows=[]
for initial in (base+"/usr/bin/swiftc",base+"/usr/bin/swift-frontend",base+"/usr/bin/clang"):
    path=initial
    trace=[]
    for hop in range(6):
        if not path.startswith(base+"/") or os.path.normpath(path)!=path: raise RuntimeError("toolchain path escaped")
        st=os.lstat(path)
        row={"path":path,"metadata11":[str(x) for x in (st.st_dev,st.st_ino,st.st_mode,st.st_uid,st.st_gid,st.st_nlink,st.st_size,st.st_blocks,st.st_atime_ns,st.st_mtime_ns,st.st_ctime_ns)]}
        trace.append(row)
        if stat.S_ISLNK(st.st_mode):
            target=os.readlink(path);row["target"]=target
            path=os.path.normpath(target if target.startswith("/") else os.path.join(os.path.dirname(path),target))
        else:
            if not stat.S_ISREG(st.st_mode):raise RuntimeError("not regular")
            break
    else:raise RuntimeError("link bound")
    rows.append({"requested":initial,"physical":path,"trace":trace})
free={}
for label,path in (("root","/"),("development","/mnt/development")):
    v=os.statvfs(path);free[label]=v.f_bavail*v.f_frsize
with open("/proc/meminfo","rb") as f:
    raw=f.read(65537)
if len(raw)>65536:raise RuntimeError("meminfo bound")
line=[x.split() for x in raw.splitlines() if x.startswith(b"MemAvailable:")]
if len(line)!=1 or len(line[0])!=3 or line[0][2]!=b"kB":raise RuntimeError("meminfo")
print(json.dumps({"schema":"pinkha-existing-swift-physical-path-observation-v1","host":os.uname().nodename,"machine":os.uname().machine,"rows":rows,"freeBytes":free,"MemAvailable":int(line[0][1])*1024,"payloadBytes":0,"compilerInvocations":0,"children":0,"targetWrites":0,"seconds":time.monotonic()-start},sort_keys=True,separators=(",",":")))
