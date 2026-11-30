import os,json,resource
resource.setrlimit(resource.RLIMIT_AS,(67108864,67108864))
resource.setrlimit(resource.RLIMIT_CPU,(2,3))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
r=os.statvfs("/var/lib")
free=r.f_bavail*r.f_frsize
with open("/proc/meminfo","rb") as f: data=f.read(65537)
assert len(data)<=65536
rows=[x.split() for x in data.splitlines() if x.startswith(b"MemAvailable:")]
assert len(rows)==1 and rows[0][2]==b"kB"
mem=int(rows[0][1])*1024
reservation=2*((2878235+4095)//4096)*4096+131072
print(json.dumps({"schema":"pinkha-native56-controls-transfer-admission-v1","rootFreeBytes":free,"MemAvailableBytes":mem,"sourceBytes":2878235,"transportReservation":reservation,"requiredAfterTransport":1143083008,"requiredRoot":1143083008+reservation,"children":0,"targetWrites":0},sort_keys=True),flush=True)
assert free>=1143083008+reservation and mem>=2147483648
