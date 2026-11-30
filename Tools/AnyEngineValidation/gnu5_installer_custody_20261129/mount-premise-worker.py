import os,json,time
started=time.monotonic()
opened=[]
def read_bounded(path,cap):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
    opened.append(fd)
    try:
        out=b""
        while True:
            if time.monotonic()-started>=3: raise RuntimeError("three-second read bound")
            part=os.read(fd,min(8192,cap+1-len(out)))
            if not part: break
            out+=part
            if len(out)>cap: raise RuntimeError("finite original file cap")
        return out.decode("utf-8","strict")
    finally:
        os.close(fd)
        opened.remove(fd)
raw=read_bounded("/proc/"+str(os.getpid())+"/mountinfo",65536)
mem=read_bounded("/proc/meminfo",65536)
rows=[]
for line in raw.splitlines():
    fields=line.split()
    i=fields.index("-")
    rows.append({"id":fields[0],"parent":fields[1],"dev":fields[2],"root":fields[3],"mountpoint":fields[4],"mountOptions":fields[5].split(","),"optional":fields[6:i],"fstype":fields[i+1],"source":fields[i+2],"superOptions":fields[i+3].split(",")})
paths=["/","/mnt/development","/mnt/development/toolchains/go1.27.4/go","/root/go/pkg/mod","/usr","/usr/bin","/usr/include","/usr/lib","/lib"]
def covering(path):
    valid=[r for r in rows if path==r["mountpoint"] or (r["mountpoint"]=="/" and path.startswith("/")) or path.startswith(r["mountpoint"]+"/")]
    return max(valid,key=lambda r:len(r["mountpoint"]))
roots={}
for path in ["/","/mnt/development"]:
    v=os.statvfs(path);roots[path]=v.f_bavail*v.f_frsize
avail=[x.split() for x in mem.splitlines() if x.startswith("MemAvailable:")]
if len(avail)!=1 or avail[0][2]!="kB":raise RuntimeError("MemAvailable")
report={"schema":"pinkha-current-native-public-mount-premise-readonly-v1","timeNS":str(time.time_ns()),"mountinfoRaw":raw,"mountinfoRows":len(rows),"covering":{p:covering(p) for p in paths},"freeBytes":roots,"MemAvailableBytes":int(avail[0][1])*1024,"openedDescriptorsRemaining":len(opened),"targetWrites":0,"children":0,"seconds":time.monotonic()-started}
print(json.dumps(report,sort_keys=True,separators=(",",":")))
