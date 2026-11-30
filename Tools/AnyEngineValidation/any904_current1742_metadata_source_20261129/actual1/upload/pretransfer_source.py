import sys
sys.dont_write_bytecode=True
import os,json,time,resource,signal
start=time.monotonic()
def need(v,s):
 if not v:raise RuntimeError(s)
def stop(n,f):raise TimeoutError("five-second resource observation")
for kind,wanted in ((resource.RLIMIT_AS,(67108864,67108864)),(resource.RLIMIT_CPU,(2,3)),(resource.RLIMIT_FSIZE,(0,0)),(resource.RLIMIT_CORE,(0,0))):
 old=resource.getrlimit(kind)
 limits=tuple(c if x==resource.RLIM_INFINITY else min(x,c) for x,c in zip(old,wanted))
 resource.setrlimit(kind,limits)
signal.signal(signal.SIGALRM,stop);signal.setitimer(signal.ITIMER_REAL,5)
need(os.uname().nodename=="torah-social" and os.uname().machine=="aarch64" and os.geteuid()==0,"fixed Oracle")
with open("/proc/meminfo","r") as f:data=f.read(65537)
need(len(data)<=65536,"bounded memory metadata")
memory=int(next(s.split()[1] for s in data.splitlines() if s.startswith("MemAvailable:")))*1024
def free(p):
 v=os.statvfs(p)
 return v.f_bavail*v.f_frsize
r={"schema":"pinkha-any904-current-resource-observation-v1","atUTC":time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime()),"rootFreeBytes":free("/"),"developmentFreeBytes":free("/mnt/development"),"MemAvailableBytes":memory,"targetBytesRead":0,"targetWrites":0,"children":0}
need(r["rootFreeBytes"]>=1140850688+8*1024*1024 and memory>=2147483648,"original ANY metadata floor plus bounded transfer/install headroom")
need(time.monotonic()-start<5,"deadline")
print(json.dumps(r,sort_keys=True),flush=True)
need(time.monotonic()-start<5,"post-emission deadline")
signal.setitimer(signal.ITIMER_REAL,0)
