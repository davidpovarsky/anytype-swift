import os,sys
sys.dont_write_bytecode=True
import datetime,json,resource,signal,time
START=time.monotonic()
DEADLINE=START+10
MAX_PROCESSES=2048
resource.setrlimit(resource.RLIMIT_AS,(134217728,134217728))
resource.setrlimit(resource.RLIMIT_CPU,(3,4))
resource.setrlimit(resource.RLIMIT_NOFILE,(32,32))
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
def need(ok,msg):
 if not ok: raise RuntimeError(msg)
def tick():
 need(time.monotonic()<DEADLINE,"ten-second diagnostic deadline")
 need(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<67108864,"64MiB diagnostic RSS bound")
def alarm(*unused): raise TimeoutError("diagnostic deadline")
signal.signal(signal.SIGALRM,alarm)
signal.setitimer(signal.ITIMER_REAL,10)
def read_small(path,cap):
 tick()
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:
  value=os.read(fd,cap+1)
  need(len(value)<=cap,"bounded proc metadata")
  return value
 finally: os.close(fd)
def info(pid):
 base="/proc/"+str(pid)+"/"
 def identity():
  raw=read_small(base+"stat",8192)
  pos=raw.rfind(b")")
  need(pos>0,"proc stat grammar")
  fields=raw[pos+2:].split()
  need(len(fields)>=20,"proc stat fields")
  return int(fields[19]),raw[raw.find(b"(")+1:pos].decode("utf-8","replace")[:128]
 before,comm=identity()
 data=read_small(base+"io",8192).decode("ascii")
 values={}
 for line in data.splitlines():
  name,number=line.split(":",1)
  if name in ("write_bytes","cancelled_write_bytes","wchar","syscw"):
   values[name]=int(number.strip())
 need(len(values)==4,"complete I/O counters")
 after,_=identity()
 need(before==after,"same current process identity during observation")
 return {"pid":pid,"startTicks":before,"comm":comm,"counters":values}
def snapshot():
 rows={}
 unavailable=0
 with os.scandir("/proc") as items:
  count=0
  for item in items:
   tick()
   if not item.name.isdigit(): continue
   count+=1
   need(count<=MAX_PROCESSES,"bounded current process inventory")
   try:
    item=info(int(item.name))
    rows[(item["pid"],item["startTicks"])]=item
   except (FileNotFoundError,ProcessLookupError,PermissionError):
    unavailable+=1
 return rows,unavailable
def capacity():
 out={}
 for name,path in (("root","/var/lib"),("development","/mnt/development/projects"),("tmpfs","/dev/shm")):
  v=os.statvfs(path)
  out[name]=v.f_bavail*v.f_frsize
 return out
result={"schema":"pinkha-current-writer-io-counter-diagnosis-v1","status":"OBSERVATION_ONLY_NO_TEST_OR_CENSUS_ACCEPTANCE","applicationOrUserFileContentRead":False,"argvOrEnvironmentRead":False,"filesDeleted":0,"filesCreatedByDiagnostic":0,"childrenCreated":0,"originalAcceptanceGatesChanged":False,"censusReplayed":False}
try:
 result["startedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat()
 result["capacityBefore"]=capacity()
 first,failed1=snapshot()
 sample_start=time.monotonic()
 time.sleep(2)
 second,failed2=snapshot()
 elapsed=time.monotonic()-sample_start
 changed=[]
 all_delta=0
 for key,current in second.items():
  old=first.get(key)
  if old is None: continue
  delta={name:current["counters"][name]-old["counters"][name] for name in current["counters"]}
  need(all(value>=0 for value in delta.values()),"nonnegative counters in same process lifetime")
  all_delta+=delta["write_bytes"]
  if delta["write_bytes"] or delta["wchar"]:
   changed.append({"pid":key[0],"startTicks":key[1],"comm":current["comm"],"counterDelta":delta})
 changed.sort(key=lambda item:(-item["counterDelta"]["write_bytes"],-item["counterDelta"]["wchar"],item["pid"]))
 result.update(secondsBetweenSnapshots=elapsed,processesBefore=len(first),processesAfter=len(second),unavailableBefore=failed1,unavailableAfter=failed2,newLifetimes=len(set(second)-set(first)),endedLifetimes=len(set(first)-set(second)),topCurrentWriters=changed[:12],sameLifetimeWriteBytesDelta=all_delta,capacityAfter=capacity(),endedAtUTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),interpretation="These are two current process I/O counter snapshots. write_bytes is not path-specific or net filesystem allocation. No historical free-space change is attributed. No process arguments, environment, application or user file content, file-descriptor links or cache namespace were read.")
 tick()
except BaseException as exc:
 result["status"]="DIAGNOSTIC_INCOMPLETE"
 result["error"]=type(exc).__name__+": "+str(exc)[:1024]
finally:
 signal.setitimer(signal.ITIMER_REAL,0)
 result["elapsedSeconds"]=time.monotonic()-START
 body=(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")
 need(len(body)<=32768,"bounded diagnostic stdout")
 sys.stdout.buffer.write(body)
 sys.stdout.buffer.flush()
raise SystemExit(0 if result["status"]=="OBSERVATION_ONLY_NO_TEST_OR_CENSUS_ACCEPTANCE" else 1)
