import os,sys,stat,time,json,hashlib,zipfile,pathlib,resource,ctypes,signal,io,struct
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/workspace/scratch/ae335eba85e3/miniapps_otzaria/app9/original-custody\",\"archive\":{\"bytes\":446657608,\"mode\":384,\"path\":\"/workspace/scratch/ae335eba85e3/miniapps_otzaria/app9/original-custody/app.evidence.original.zip\",\"sha256\":\"64fe9ba3856c474ac2a7da04c5d108999f82bd09e5fd811b74f4759360390cb8\"},\"index\":{\"name\":\"app.zip-members.original.json\",\"bytes\":174637,\"sha256\":\"69d847ea535c6b7a525d8a4b635855bdfac0bf6ec131af213724f145595fad79\"},\"rows\":[\"commands/app/command.json\",\"commands/app/process-exit.json\",\"commands/app/result.json\",\"current-sdk-materialization.json\",\"equatable-macro-approval-before-app.json\",\"main56-resolution-before-compiler.json\",\"native-original-identity.json\"],\"log\":\"commands/app/original.log\",\"failure\":\"failure.json\",\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"maxSelectedBytes\":65536,\"maxLogBytes\":33554432,\"deadline\":40}")
START=time.monotonic()
def require(v,m):
 if not v:raise ValueError(m)
def local_memory():
 require(sys.platform=="linux" and (os.geteuid(),os.getegid())==(1000,1000),"exact admitted local Linux identity")
 values={}
 with open("/proc/meminfo","r",encoding="ascii") as stream:
  for line in stream:
   key,colon,value=line.partition(":")
   if key in ("MemTotal","MemAvailable"):
    words=value.split()
    require(colon==":" and len(words)==2 and words[1]=="kB" and words[0].isdigit() and key not in values,"original kernel memory grammar")
    values[key]=int(words[0])*1024
 require(set(values)=={"MemTotal","MemAvailable"} and 0<values["MemAvailable"]<=values["MemTotal"],"positive kernel memory availability")
 return {"availableBytes":values["MemAvailable"],"totalBytes":values["MemTotal"],"method":"Local Linux /proc/meminfo MemAvailable kB times1024; no cache or swap estimate"}
ROOT=pathlib.Path(S["root"])
def live():
 require(time.monotonic()-START<S["deadline"],"finite original-source read deadline")
 v=os.statvfs(ROOT);require(v.f_bavail*v.f_frsize>=S["liveBytes"],"unchanged original read live floor")
def meta(st):
 return {k:str(getattr(st,k)) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns","st_blocks")}
def opened(p,sz):
 require(p.resolve()==p,"exact physical original")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME)
 st=os.fstat(fd);require(stat.S_ISREG(st.st_mode) and st.st_uid==1000 and st.st_gid==1000 and st.st_nlink==1 and stat.S_IMODE(st.st_mode)==0o600 and st.st_size==sz,"original owner/type/mode/size")
 require(meta(st)==meta(p.lstat()),"named original equals opened")
 return os.fdopen(fd,"rb"),meta(st)
def check_before_after(f,p,b):
 require(meta(os.fstat(f.fileno()))==b and meta(p.lstat())==b,"whole original metadata unchanged")
memory=local_memory();v=os.statvfs(ROOT)
admission={"at":time.time(),"freeBytes":v.f_bavail*v.f_frsize,"requiredFreeBytes":S["admissionBytes"],"memoryBytes":memory["availableBytes"],"requiredMemoryBytes":S["memoryBytes"]}
print(json.dumps({"admission":admission},sort_keys=True),flush=True)
require(admission["freeBytes"]>=S["admissionBytes"] and admission["memoryBytes"]>=S["memoryBytes"],"original evidence read admission")
signal.alarm(S["deadline"])
fi,ib=opened(ROOT/S["index"]["name"],S["index"]["bytes"])
with fi:
 raw=fi.read(S["index"]["bytes"]+1);require(hashlib.sha256(raw).hexdigest()==S["index"]["sha256"],"original whole index")
 index=json.loads(raw);check_before_after(fi,ROOT/S["index"]["name"],ib)
mapping={r["path"]:r for r in index["members"]}
S["rows"]=[mapping[name] for name in S["rows"]]
S["log"]=mapping[S["log"]];S["failure"]=mapping[S["failure"]]
f,before=opened(pathlib.Path(S["archive"]["path"]),S["archive"]["bytes"])
out={"schema":"pinkha-current-app-failure-existing-original-read-v1","admission":admission,"rows":[],"commandClosures":[],"nativePrefix":[],"childrenStarted":0,"archiveDownloads":0,"targetFilesCreated":1}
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
    out["commandClosures"].append({"path":n,"status":result.get("status"),"exitCode":result.get("exitCode"),"pgid":end.get("pgid"),"ownedGroupAbsent":end.get("ownedGroupAbsent"),"finalOwnedGroupAbsent":result.get("ownedGroupAbsent"),"stopReason":end.get("stopReason"),"termination":end.get("termination"),"cleanupErrors":end.get("cleanupErrors"),"resultOriginal":mapping[n],"commandOriginal":mapping[n.rsplit("/",1)[0]+"/command.json"],"processExitOriginal":mapping[n.rsplit("/",1)[0]+"/process-exit.json"]})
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
out.update(status="PASS_EXISTING_ORIGINALS_READ_ONLY",archiveMetadataBefore=before,archiveMetadataAfter=before,indexMetadataBefore=ib,indexMetadataAfter=ib,allMetadataUnchanged=True,elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
for row in out["commandClosures"]:
 for key in ("resultOriginal","commandOriginal","processExitOriginal"):row.pop(key,None)
out["appLog"].pop("firstContexts",None)
out["appLog"].pop("tail",None)
out["appLog"]["largeContextLinesNotReturned"]=True
out["appLog"]["allDistinctErrorAndWarningLinesReturned"]=False
warnings=out["appLog"].pop("distinctWarnings")
warning_bytes=json.dumps(warnings,sort_keys=True,separators=(",",":")).encode()
out["appLog"]["completeWarningSet"]={"distinctCount":len(warnings),"canonicalBytes":len(warning_bytes),"sha256":hashlib.sha256(warning_bytes).hexdigest(),"retainedWholeInOriginalCompilerLog":True}
out["appLog"]["warningExamples"]=warnings[:3]
candidates=out["appLog"].pop("distinctErrors")
import re
out["appLog"]["candidateErrorLines"]=candidates
out["appLog"]["genuineCompilerDiagnostics"]=[row for row in candidates if re.match(r"^/.*:[0-9]+:[0-9]+: (?:fatal )?error:",row["text"])]
out["appLog"]["diagnosticEchoes"]=[row for row in candidates if re.match(r"^\s*\|\s*[`| -]*error:",row["text"])]
out["appLog"]["allGenuineErrorLinesReturned"]=True
out["appLog"]["moduleProgress"]=[{"line":i+1,"text":line} for i,line in enumerate(lines) if len(line)<4096 and (
 ("PinkhaHanlinMessageView.swift" in line and line.startswith("SwiftCompile ")) or
 ("PinkhaAnyHanlin" in line and (line.startswith("SwiftEmitModule ") or line.startswith("Touch "))) or
 ("ProtobufMessages.framework" in line and (line.startswith("Touch ") or line.startswith("CodeSign ")))
)]
encoded=json.dumps(out,sort_keys=True,separators=(",",":"))
require(len(encoded.encode())<=192*1024,"bounded complete diagnostic observation")
output=ROOT/"causal-qualification.original.json"
fd=os.open(output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as stream:stream.write((encoded+"\n").encode())
print(json.dumps({"qualification":{"path":str(output),"bytes":len((encoded+"\n").encode()),"sha256":hashlib.sha256((encoded+"\n").encode()).hexdigest()},"status":out["status"],"appLog":{k:out["appLog"][k] for k in ("original","lineCount","errorOccurrences","candidateErrorLines","genuineCompilerDiagnostics","terminal","moduleProgress")},"failures":[r for r in out["commandClosures"] if r["exitCode"]!=0 or r.get("finalOwnedGroupAbsent") is not True],"elapsedSeconds":out["elapsedSeconds"],"freeAfter":out["freeAfter"],"allMetadataUnchanged":out["allMetadataUnchanged"]},sort_keys=True),flush=True)
