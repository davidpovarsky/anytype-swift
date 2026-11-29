import os,json,resource
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
rows={}
for path in ("/var/lib","/mnt/development","/dev/shm"):
    v=os.statvfs(path)
    rows[path]={"availableBytes":v.f_bavail*v.f_frsize,"availableInodes":v.f_favail}
with open("/proc/meminfo","rb") as f:
    data=f.read(65537)
if len(data)>65536: raise RuntimeError("bounded meminfo")
mem=[x.split() for x in data.splitlines() if x.startswith(b"MemAvailable:")]
if len(mem)!=1 or mem[0][2]!=b"kB": raise RuntimeError("meminfo format")
print(json.dumps({"schema":"pinkha-finite-resource-diagnostic-only-v1","filesystems":rows,"MemAvailableBytes":int(mem[0][1])*1024,"admission":False,"targetWrites":0,"childProcesses":0,"priorFailedAttemptNotRetried":True},sort_keys=True))
