import os,sys,json,hashlib,zipfile,pathlib,time,signal,resource,re
ROOT=pathlib.Path("/workspace/scratch/ae335eba85e3/apple_release/app8-original-custody")
START=time.monotonic();signal.alarm(40)
def require(v,m):
 if not v:raise ValueError(m)
def meta(s):return {k:str(getattr(s,k)) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns","st_blocks")}
def pulse():
 v=os.statvfs(ROOT)
 require(v.f_bavail*v.f_frsize>=2281701376 and time.monotonic()-START<40,"original read floor/deadline")
def read_ref(p,sz,sha):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);s=os.fstat(fd);m=meta(s)
 require((s.st_uid,s.st_gid)==(1000,1000) and s.st_nlink==1 and s.st_mode&0o777==0o600 and s.st_size==sz,"exact original metadata")
 with os.fdopen(fd,"rb") as f:
  b=f.read(sz+1);require(len(b)==sz and hashlib.sha256(b).hexdigest()==sha,"whole original hash")
  require(meta(os.fstat(f.fileno()))==m==meta(p.lstat()),"whole original metadata stable")
 return b,m
v=os.statvfs(ROOT);mem={}
with open("/proc/meminfo") as f:
 for l in f:
  k,_,s=l.partition(":")
  if k=="MemAvailable":mem[k]=int(s.split()[0])*1024
admission={"freeBytes":v.f_bavail*v.f_frsize,"availableMemoryBytes":mem["MemAvailable"],"requiredFreeBytes":2315255808,"requiredMemoryBytes":1073741824}
require(admission["freeBytes"]>=admission["requiredFreeBytes"] and admission["availableMemoryBytes"]>=admission["requiredMemoryBytes"],"original causal context admission")
qb,qm=read_ref(ROOT/"causal-qualification.original.json",59583,"c992b892f1a235e9ef9967321d6e58d014be3937935bb25e5e22697287fb7f65")
q=json.loads(qb);archive=ROOT/"app.evidence.original.zip"
fd=os.open(archive,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);s=os.fstat(fd);before=meta(s)
require(before==q["archiveMetadataAfter"] and s.st_size==446574741,"exact qualified archive metadata")
with os.fdopen(fd,"rb") as f:
 with zipfile.ZipFile(f) as z:
  b=z.read("commands/app/original.log");pulse()
  require(len(b)==13841476 and hashlib.sha256(b).hexdigest()=="97d69beb0d3c9933fbf4b485fbd1022ca6fb1e32581ad2f65c64931e6f7d57d6","whole original App8 compiler member")
  lines=b.decode("utf-8").splitlines()
  diagnostic_indices=[i for i,l in enumerate(lines) if re.match(r"^(?:macro expansion #expect:|/.*:[0-9]+:[0-9]+:)(?:.*)?error:",l)]
  contexts=[]
  for i in diagnostic_indices:
   lo=max(0,i-14);hi=min(len(lines),i+17)
   contexts.append({"diagnosticLine":i+1,"startLine":lo+1,"endLine":hi,"lines":[{"line":j+1,"text":lines[j]} for j in range(lo,hi)]})
  progress=[{"line":i+1,"text":l} for i,l in enumerate(lines) if (
   (l.startswith(("Ld ","CodeSign ","Touch ","Validate ")) and ("/Anytype.app" in l or "AnytypeTests" in l)) or
   l.startswith(("** TEST","** BUILD","Testing failed:","The following build commands failed:")))]
  argv=[r for r in q["rows"] if r["path"] in ("commands/app/command.json","commands/app/result.json","commands/app/process-exit.json")]
  target_sections=[]
  for i in diagnostic_indices:
   p=max((j for j in range(i) if lines[j].startswith(("SwiftCompile ","SwiftEmitModule ","Ld "))),default=0)
   target_sections.append({"diagnosticLine":i+1,"compilerStepLine":p+1,"compilerStep":lines[p],"following":[{"line":j+1,"text":lines[j]} for j in range(p+1,min(p+6,len(lines)))]})
  full=b
 require(meta(os.fstat(f.fileno()))==before==meta(archive.lstat()),"archive metadata after original log read")
out={"schema":"pinkha-app8-complete-causal-blocks-v1","run":46377738218,"source":"e156736406627502d513aade9c91d5fbbb5666ad","admission":admission,"archive":str(archive),"archiveSHA256":"fcb52efba4ba489d780e5f11e2d30bbff7f4e01d8eb00f3318488e1d6f1cea31","log":q["appLog"]["original"],"contexts":contexts,"actualCommandOriginals":argv,"moduleProgress":progress,"compilerSections":target_sections,"childrenStarted":0,"downloads":0,"archiveMetadataUnchanged":True,"elapsedSeconds":time.monotonic()-START}
raw=(json.dumps(out,sort_keys=True,indent=2)+"\n").encode()
require(len(raw)<=256*1024 and len(full)<=33554432,"finite original context and log retention")
written=[]
for name,data in [("app.compiler.original.log",full),("causal-contexts.original.json",raw)]:
 p=ROOT/name;fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
 with os.fdopen(fd,"wb") as f:f.write(data)
 written.append({"path":str(p),"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()})
print(json.dumps({"files":written,"contexts":[{"diagnosticLine":c["diagnosticLine"],"startLine":c["startLine"],"endLine":c["endLine"]} for c in contexts],"moduleProgress":progress,"compilerSections":[{"diagnosticLine":s["diagnosticLine"],"compilerStepLine":s["compilerStepLine"],"compilerStep":s["compilerStep"]} for s in target_sections],"elapsedSeconds":out["elapsedSeconds"]},sort_keys=True))
