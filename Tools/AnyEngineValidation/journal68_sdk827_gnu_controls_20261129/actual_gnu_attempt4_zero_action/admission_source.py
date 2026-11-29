import os,json,resource,signal,time
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
signal.alarm(4)
assert os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.getuid()==os.geteuid()==0
r=os.statvfs("/")
d=os.statvfs("/mnt/development")
fd=os.open("/proc/meminfo",os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
try:
 b=os.read(fd,32769)
 assert len(b)<=32768 and not os.read(fd,1)
finally:
 os.close(fd)
rows=[line.split() for line in b.splitlines() if line.startswith(b"MemAvailable:")]
assert len(rows)==1 and len(rows[0])==3 and rows[0][2]==b"kB"
source_bytes=771706
reserve=2*((source_bytes+4095)//4096*4096)+131072
v={"schema":"pinkha-root-gnu-attempt4-source-admission-v1","observedAtUTC":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"rootFreeBytes":r.f_bavail*r.f_frsize,"developmentFreeBytes":d.f_bavail*d.f_frsize,"MemAvailableBytes":int(rows[0][1])*1024,"sourceBytes":source_bytes,"transportReservationBytes":reserve,"requiredRootFreeBytes":1090519040+reserve}
v["admitted"]=v["rootFreeBytes"]>=v["requiredRootFreeBytes"] and v["developmentFreeBytes"]>=536870912 and v["MemAvailableBytes"]>=1073741824
print(json.dumps(v,sort_keys=True,separators=(",",":")))
raise SystemExit(0 if v["admitted"] else 1)
