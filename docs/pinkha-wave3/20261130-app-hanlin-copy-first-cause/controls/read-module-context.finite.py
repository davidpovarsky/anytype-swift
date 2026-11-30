import os,sys,stat,time,json,hashlib,zipfile,pathlib,resource,ctypes,signal,io,struct
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/Users/m1/builds/pinkha-current-app-run-46346122871-20261130-1\",\"archive\":{\"bytes\":445810384,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46346122871-20261130-1/app.evidence.original.zip\",\"sha256\":\"1f0144f25f9467d4d45d3997bb89e492e48853f60244d786a362faa99a075314\"},\"index\":{\"name\":\"app.zip-members.original.json\",\"bytes\":174646,\"sha256\":\"e2c3e61f36757861a4038bcacc17a70c87a61779b33ac78f8ae45efe2198c561\"},\"rows\":[{\"CRC\":2394861992,\"bytes\":1766,\"mode\":33188,\"path\":\"commands/app/command.json\",\"sha256\":\"2bbc6535d60a0936f571f121c305b72d2dd59a3be34cc4c12a0f94c998e3d36a\"},{\"CRC\":1805767611,\"bytes\":2063,\"mode\":33188,\"path\":\"commands/app/process-exit.json\",\"sha256\":\"d8592ae2f7a21e352ccdec805a1da7552b7865a727de778d8f257995f8ad7494\"},{\"CRC\":1466494041,\"bytes\":2268,\"mode\":33188,\"path\":\"commands/app/result.json\",\"sha256\":\"f01fff6005216050dc6a0e887dec5c1e42cf35b4043bbbe2a314def32d505b66\"},{\"CRC\":3368385448,\"bytes\":1429,\"mode\":33188,\"path\":\"current-sdk-materialization.json\",\"sha256\":\"b0fd182ebcd85c925fa0d9a85fe876e33074f30d932092bed6b1a363c45c2254\"},{\"CRC\":851947108,\"bytes\":2785,\"mode\":33188,\"path\":\"equatable-macro-approval-before-app.json\",\"sha256\":\"dbebc2a0fb3ee67c8e6d14a1602fce4a686f5c235b7efdc6b163cb385340cc72\"},{\"CRC\":3622857240,\"bytes\":3205,\"mode\":33188,\"path\":\"main56-resolution-before-compiler.json\",\"sha256\":\"e8a78e15a9555671fb8c15387bd753423bfac4fb8940f654769f1305816efd48\"},{\"CRC\":3377073425,\"bytes\":4559,\"mode\":33188,\"path\":\"native-original-identity.json\",\"sha256\":\"89c3fb5bf1c622d107e279df35310ff1d4f09a369c31dedee1ab9125840bbfac\"}],\"log\":{\"CRC\":245555929,\"bytes\":10642276,\"mode\":33188,\"path\":\"commands/app/original.log\",\"sha256\":\"becea201ef4dca24f2fd356b0b602fa2f0f31d18a6f671d945a83f88e43a20fd\"},\"failure\":{\"CRC\":3304054901,\"bytes\":209338,\"mode\":33188,\"path\":\"failure.json\",\"sha256\":\"7ab0076a598c8c21250d46b2e0bbca82542ee4e4c4c28053caf0a0257b7a6949\"},\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"maxSelectedBytes\":65536,\"maxLogBytes\":10642276,\"deadline\":40}")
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
    out["commandClosures"].append({"path":n,"status":result.get("status"),"exitCode":result.get("exitCode"),"pgid":end.get("pgid"),"ownedGroupAbsent":end.get("ownedGroupAbsent"),"stopReason":end.get("stopReason"),"termination":end.get("termination"),"cleanupErrors":end.get("cleanupErrors"),"resultOriginal":mapping[n],"commandOriginal":mapping[n.rsplit("/",1)[0]+"/command.json"],"processExitOriginal":mapping[n.rsplit("/",1)[0]+"/process-exit.json"]})
  log=whole(S["log"]["path"]);require(len(log)<=S["maxLogBytes"] and len(log)==S["log"]["bytes"] and hashlib.sha256(log).hexdigest()==S["log"]["sha256"],"exact original App compiler log")
  lines=log.decode("utf-8").splitlines()
  error_rows={}; warning_rows={}; terminal=[]
  for i,line in enumerate(lines):
   if "error:" in line.lower() or "fatal error" in line.lower():error_rows.setdefault(line,[]).append(i+1)
   elif "warning:" in line.lower():warning_rows.setdefault(line,[]).append(i+1)
   if "** BUILD" in line:terminal.append({"line":i+1,"text":line})
  out["appLog"]={"original":S["log"],"lineCount":len(lines),"errorOccurrences":sum(len(v) for v in error_rows.values()),"distinctErrors":[{"text":k,"lines":v} for k,v in error_rows.items()],"warningOccurrences":sum(len(v) for v in warning_rows.values()),"distinctWarnings":[{"text":k,"lines":v} for k,v in warning_rows.items()],"firstContexts":[{"line":positions[0],"lines":lines[max(0,positions[0]-6):positions[0]+5]} for positions in list(error_rows.values())[:16]],"terminal":terminal,"tail":lines[-35:],"originalLogWholeRead":True,"originalLogRetainedInZIP":True}
  failure=json.loads(whole(S["failure"]["path"]))
  out["failureOriginal"]={"ref":S["failure"],"keys":sorted(failure),"summary":{k:failure.get(k) for k in ("status","error","failure","traceback","allGroupsClosed","allKnownGroupsClosed","finishedAt","startedAt")}}
 check_before_after(f,pathlib.Path(S["archive"]["path"]),before)
out.update(status="PASS_EXISTING_ORIGINALS_READ_ONLY",archiveMetadataBefore=before,archiveMetadataAfter=before,indexMetadataBefore=ib,indexMetadataAfter=ib,allMetadataUnchanged=True,elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
for row in out["commandClosures"]:
 for key in ("resultOriginal","commandOriginal","processExitOriginal"):row.pop(key,None)
out["appLog"].pop("firstContexts",None)
out["appLog"].pop("tail",None)
out["appLog"]["largeContextLinesNotReturned"]=True
out["appLog"]["allDistinctErrorAndWarningLinesReturned"]=True
module=[]
for i,line in enumerate(lines):
 if (line.startswith("SwiftCompile normal arm64 /") and "PinkhaHeartCutoverResponseConformance.swift" in line) or (line.startswith(("SwiftEmitModule ","Ld ","CodeSign ","Touch ")) and "ProtobufMessages" in line):
  module.append({"line":i+1,"text":line if len(line)<=4096 else None,"characters":len(line),"sha256":hashlib.sha256(line.encode()).hexdigest(),"oversizedOriginalLineRetained":len(line)>4096})
causal=[]
for i in range(max(0,43539-15),min(len(lines),43539+25)):
 line=lines[i]
 causal.append({"line":i+1,"text":line if len(line)<=4096 else None,"characters":len(line),"sha256":hashlib.sha256(line.encode()).hexdigest(),"oversizedOriginalLineRetained":len(line)>4096})
out={"schema":"pinkha-app3-original-module-progress-and-causal-context-v1","status":out["status"],"admission":out["admission"],"archive":S["archive"],"log":S["log"],"moduleProgress":module,"causalContext":causal,"firstCausalError":out["appLog"]["distinctErrors"],"allMetadataUnchanged":out["allMetadataUnchanged"],"archiveMetadataBefore":out["archiveMetadataBefore"],"archiveMetadataAfter":out["archiveMetadataAfter"],"childrenStarted":0,"archiveDownloads":0,"targetFilesCreated":0,"elapsedSeconds":out["elapsedSeconds"],"peakResidentBytes":out["peakResidentBytes"],"freeAfter":out["freeAfter"]}
encoded=json.dumps(out,sort_keys=True,separators=(",",":"))
require(len(encoded.encode())<=192*1024,"bounded complete diagnostic observation")
print(encoded,flush=True)
