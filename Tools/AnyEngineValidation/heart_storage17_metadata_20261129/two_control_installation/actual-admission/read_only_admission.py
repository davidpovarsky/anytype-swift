import json, os, time
with open("/proc/meminfo","rb") as f:
    raw=f.read(65537)
if len(raw)>65536:
    raise RuntimeError("bounded memory metadata")
rows=[line.split() for line in raw.splitlines() if line.startswith(b"MemAvailable:")]
if len(rows)!=1 or len(rows[0])!=3 or rows[0][2]!=b"kB":
    raise RuntimeError("exact MemAvailable")
space=lambda p:(lambda s:s.f_bavail*s.f_frsize)(os.statvfs(p))
value={"schema":"pinkha-heart17-before-small-source-transfer-admission-v1","timeNS":str(time.time_ns()),"rootFreeBytes":space("/"),"developmentFreeBytes":space("/mnt/development"),"MemAvailableBytes":int(rows[0][1])*1024,"requiredRootBytes":1140850688+4194304,"requiredMemoryBytes":2147483648,"reservedTotalTaskBytes":4194304,"targetWrites":0,"children":0}
value["admitted"]=value["rootFreeBytes"]>=value["requiredRootBytes"] and value["MemAvailableBytes"]>=value["requiredMemoryBytes"]
print(json.dumps(value,sort_keys=True))
if not value["admitted"]:
    raise SystemExit(1)
