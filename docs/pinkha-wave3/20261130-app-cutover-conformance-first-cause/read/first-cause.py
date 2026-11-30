import os,sys,stat,time,json,hashlib,zipfile,pathlib,resource,ctypes,signal,io,struct
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1\",\"archive\":{\"bytes\":444983445,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1/app.evidence.original.zip\",\"sha256\":\"7ddf2dd2ffcb8e5907f7ef03a008e91d0090932b5bf230d47be33de907083abe\"},\"index\":{\"bytes\":174625,\"name\":\"app.zip-members.original.json\",\"sha256\":\"7d217ff488e5112aeee15698b01423f60c55804066284e06734feb3a465a63be\"},\"rows\":[{\"CRC\":2546504696,\"bytes\":1766,\"mode\":33188,\"path\":\"commands/app/command.json\",\"sha256\":\"e41a8a289613b85de1aa629ccd600f501aaffc539d60a4bab35d49bc10e1be20\"},{\"CRC\":1801584639,\"bytes\":2068,\"mode\":33188,\"path\":\"commands/app/process-exit.json\",\"sha256\":\"ee5406a5166f77286aa44db066b5d4202c13e7ab2f18ef9569e2978d122ba2b2\"},{\"CRC\":2500930177,\"bytes\":2272,\"mode\":33188,\"path\":\"commands/app/result.json\",\"sha256\":\"b9ad1f2aaab8f00aed05f36abece1aab762c7cd7a5f34f7651040345e16ec9cb\"},{\"CRC\":2446923621,\"bytes\":3205,\"mode\":33188,\"path\":\"main56-resolution-before-compiler.json\",\"sha256\":\"e4e12598a74522b3ad2db01ce0b375ff4f39f51104ebeb8a57bde76e689a79aa\"},{\"CRC\":655646075,\"bytes\":2785,\"mode\":33188,\"path\":\"equatable-macro-approval-before-app.json\",\"sha256\":\"804ddb6b5e2f5495d14fd743d512bddff97417d23bc417c2c9b6edf21dc48ef5\"},{\"CRC\":613680898,\"bytes\":1429,\"mode\":33188,\"path\":\"current-sdk-materialization.json\",\"sha256\":\"06e4a40c6c7b7cb49939c50b058724a34f754dfc759511a5c24b4311d9ae3906\"},{\"CRC\":3377073425,\"bytes\":4559,\"mode\":33188,\"path\":\"native-original-identity.json\",\"sha256\":\"89c3fb5bf1c622d107e279df35310ff1d4f09a369c31dedee1ab9125840bbfac\"}],\"log\":{\"CRC\":2642529084,\"bytes\":4554909,\"mode\":33188,\"path\":\"commands/app/original.log\",\"sha256\":\"20f1794ad9b397ddf286ff77910a8a8e69e70ddbc9e316f2453038dffb37bd1b\"},\"failure\":{\"CRC\":3408136429,\"bytes\":209485,\"mode\":33188,\"path\":\"failure.json\",\"sha256\":\"67ab4011c919e2d2118732d4ef62a1de92e5ed31b2e725b196343811d92779fb\"},\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"maxSelectedBytes\":65536,\"maxLogBytes\":8388608,\"deadline\":40}")
START=time.monotonic()
def require(v,m):
 if not v:raise ValueError(m)
def mac_memory():
 require(sys.platform=="darwin" and os.uname().machine=="arm64" and (os.geteuid(),os.getegid())==(501,20),"exact existing Mac identity")
 lib=ctypes.CDLL("/usr/lib/libSystem.B.dylib")
 lib.mach_host_self.restype=ctypes.c_uint32
 lib.host_page_size.argtypes=[ctypes.c_uint32,ctypes.POINTER(ctypes.c_uint32)]
 lib.host_page_size.restype=ctypes.c_int
 lib.host_statistics.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.POINTER(ctypes.c_uint32),ctypes.POINTER(ctypes.c_uint32)]
 lib.host_statistics.restype=ctypes.c_int
 host=lib.mach_host_self(); page=ctypes.c_uint32(); data=(ctypes.c_uint32*15)(); count=ctypes.c_uint32(15)
 require(lib.host_page_size(host,ctypes.byref(page))==0 and page.value in (4096,16384),"original Mach page size")
 require(lib.host_statistics(host,2,data,ctypes.byref(count))==0 and count.value>=12,"original Mach VM counters")
 free=int(data[0])*page.value; inactive=int(data[2])*page.value
 return {"availableBytes":free+inactive,"freeBytes":free,"inactiveBytes":inactive,"pageBytes":page.value,"flavor":2,"counterCount":count.value,"method":"Mach HOST_VM_INFO free_count plus inactive_count; no purgeable double count"}
ROOT=pathlib.Path(S["root"])
def live():
 require(time.monotonic()-START<S["deadline"],"finite original-source read deadline")
 v=os.statvfs(ROOT);require(v.f_bavail*v.f_frsize>=S["liveBytes"],"unchanged original read live floor")
def meta(st):
 return {k:str(getattr(st,k)) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns","st_blocks")}
def opened(p,sz):
 require(p.resolve()==p,"exact physical original")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW)
 st=os.fstat(fd);require(stat.S_ISREG(st.st_mode) and st.st_uid==501 and st.st_gid==20 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and st.st_size==sz,"original owner/type/mode/size")
 require(meta(st)==meta(p.lstat()),"named original equals opened")
 return os.fdopen(fd,"rb"),meta(st)
def check_before_after(f,p,b):
 require(meta(os.fstat(f.fileno()))==b and meta(p.lstat())==b,"whole original metadata unchanged")
memory=mac_memory();v=os.statvfs(ROOT)
admission={"at":time.time(),"freeBytes":v.f_bavail*v.f_frsize,"requiredFreeBytes":S["admissionBytes"],"memoryBytes":memory["availableBytes"],"requiredMemoryBytes":S["memoryBytes"]}
print(json.dumps({"admission":admission},sort_keys=True),flush=True)
require(admission["freeBytes"]>=S["admissionBytes"] and admission["memoryBytes"]>=S["memoryBytes"],"original evidence read admission")
signal.alarm(S["deadline"])
fi,ib=opened(ROOT/S["index"]["name"],S["index"]["bytes"])
with fi:
 raw=fi.read(S["index"]["bytes"]+1);require(hashlib.sha256(raw).hexdigest()==S["index"]["sha256"],"original whole index")
 index=json.loads(raw);check_before_after(fi,ROOT/S["index"]["name"],ib)
mapping={r["path"]:r for r in index["members"]}
f,before=opened(pathlib.Path(S["archive"]["path"]),S["archive"]["bytes"])
out={"schema":"pinkha-current-app-failure-existing-original-read-v1","admission":admission,"rows":[],"commandClosures":[],"nativePrefix":[],"childrenStarted":0,"archiveDownloads":0,"targetFilesCreated":0}
with f:
 h=hashlib.sha256()
 for chunk in iter(lambda:f.read(1024*1024),b""):live();h.update(chunk)
 require(h.hexdigest()==S["archive"]["sha256"],"whole original artifact hash");f.seek(0)
 with zipfile.ZipFile(f) as z:
  require(set(z.namelist())==set(mapping) and len(z.namelist())==758,"original exact complete member names")
  def whole(n):
   live();r=mapping[n];i=z.getinfo(n);require(i.file_size==r["bytes"] and i.CRC==r["CRC"],"member original metadata")
   d=z.read(n);require(len(d)==r["bytes"] and hashlib.sha256(d).hexdigest()==r["sha256"],"whole original member")
   return d
  require(sum(r["bytes"] for r in S["rows"])<=S["maxSelectedBytes"],"finite original body return")
  for r in S["rows"]:out["rows"].append({"path":r["path"],"bytes":r["bytes"],"sha256":r["sha256"],"text":whole(r["path"]).decode("utf-8")})
  for n in sorted(mapping):
   if n.startswith("commands/") and n.endswith("/result.json"):
    result=json.loads(whole(n));start=json.loads(whole(n.rsplit("/",1)[0]+"/command.json"));end=json.loads(whole(n.rsplit("/",1)[0]+"/process-exit.json"))
    out["commandClosures"].append({"path":n,"status":result.get("status"),"exitCode":result.get("exitCode"),"resultKeys":sorted(result),"processExit":end})
  log=whole(S["log"]["path"]);require(len(log)<=S["maxLogBytes"] and len(log)==S["log"]["bytes"] and hashlib.sha256(log).hexdigest()==S["log"]["sha256"],"exact original App compiler log")
  lines=log.decode("utf-8").splitlines();hits=[i for i,s in enumerate(lines) if "error:" in s.lower() or "** BUILD" in s or "fatal error" in s.lower()]
  out["appLog"]={"original":S["log"],"lineCount":len(lines),"diagnosticCount":len(hits),"diagnostics":[{"line":i+1,"text":lines[i]} for i in hits[:80]],"firstContexts":[{"line":i+1,"lines":lines[max(0,i-3):i+4]} for i in hits[:12]],"tail":lines[-35:]}
  failure=json.loads(whole(S["failure"]["path"]))
  out["failureOriginal"]={"ref":S["failure"],"keys":sorted(failure),"summary":{k:failure.get(k) for k in ("status","error","failure","traceback","allGroupsClosed","allKnownGroupsClosed","finishedAt","startedAt")}}
 check_before_after(f,pathlib.Path(S["archive"]["path"]),before)
out.update(status="PASS_EXISTING_ORIGINALS_READ_ONLY",archiveMetadataBefore=before,archiveMetadataAfter=before,indexMetadataBefore=ib,indexMetadataAfter=ib,allMetadataUnchanged=True,elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print(json.dumps(out,sort_keys=True,separators=(",",":")),flush=True)
