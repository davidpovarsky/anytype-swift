import os,sys,json,pathlib,hashlib,zipfile,time,signal,stat
sys.dont_write_bytecode=True
ROOT=pathlib.Path("/workspace/scratch/ae335eba85e3/miniapps_otzaria/app9/original-custody")
START=time.monotonic();signal.alarm(40)
NAMES=["failure.json", "admission.json", "current-generated-swift-admission.json", "current-native-input-admission.json", "current-module-trees.json", "main56-seed-staging.json", "main56-checkouts-after-resolve.json", "source-contract.json", "dependencies-after-resolve.json", "commands/swift-version/original.log", "commands/xcode-version/original.log", "commands/resolve-current-main56/command.json", "commands/resolve-current-main56/process-exit.json", "commands/resolve-current-main56/result.json", "commands/app/command.json", "commands/app/process-exit.json", "commands/app/result.json", "current-sdk-materialization.json", "equatable-macro-approval-before-app.json", "main56-resolution-before-compiler.json", "native-original-identity.json", "commands/app/original.log", "source-before.json", "source-after-resolve.json", "dependencies-before.json"]
def require(v,m):
 if not v:raise ValueError(m)
def metadata(s):return {k:str(getattr(s,k)) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns","st_blocks")}
def pulse():
 v=os.statvfs(ROOT);require(v.f_bavail*v.f_frsize>=2281701376 and time.monotonic()-START<40,"original read floor and deadline")
def read(path,maximum):
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);s=os.fstat(fd);m=metadata(s)
 require(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_uid==1000 and s.st_gid==1000 and stat.S_IMODE(s.st_mode)==0o600 and s.st_size<=maximum,"original file identity")
 with os.fdopen(fd,"rb") as f:
  body=f.read(maximum+1)
  require(len(body)==s.st_size and metadata(os.fstat(f.fileno()))==m==metadata(path.lstat()),"original file custody")
 return body,m
v=os.statvfs(ROOT);memory=int(next(x.split()[1] for x in pathlib.Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
admission={"at":time.time(),"freeBytes":v.f_bavail*v.f_frsize,"MemAvailableBytes":memory,"requiredFreeBytes":2315255808,"requiredMemoryBytes":1073741824}
require(admission["freeBytes"]>=admission["requiredFreeBytes"] and memory>=admission["requiredMemoryBytes"],"selected originals admission")
raw,im=read(ROOT/"app.zip-members.original.json",262144)
require(hashlib.sha256(raw).hexdigest()=="69d847ea535c6b7a525d8a4b635855bdfac0bf6ec131af213724f145595fad79","whole original index")
index=json.loads(raw);mapping={r["path"]:r for r in index["members"]}
require(all(n in mapping for n in NAMES) and sum(mapping[n]["bytes"] for n in NAMES)<64*1024**2,"fixed original selection and allowance")
raw,qm=read(ROOT/"causal-qualification.original.json",262144)
require(hashlib.sha256(raw).hexdigest()=="d9e2db034ab55082bda62224991cbfdc3cefad2d3280c81f4673afa0ad2a859e","whole causal original")
q=json.loads(raw)
fd=os.open(ROOT/"app.evidence.original.zip",os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME);before=metadata(os.fstat(fd))
require(before==q["archiveMetadataAfter"],"same complete original archive")
out=ROOT/"selected-originals";out.mkdir(mode=0o700);rows=[]
with os.fdopen(fd,"rb") as f:
 with zipfile.ZipFile(f) as z:
  require(len(z.infolist())==758 and set(z.namelist())==set(mapping),"whole original member closure")
  for name in NAMES:
   pulse();row=mapping[name];info=z.getinfo(name)
   require(info.file_size==row["bytes"] and info.CRC==row["CRC"],"original selected member")
   data=z.read(info)
   require(len(data)==row["bytes"] and hashlib.sha256(data).hexdigest()==row["sha256"],"whole original selected body")
   target=out/name;target.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   dst=os.open(target,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   with os.fdopen(dst,"wb") as stream:stream.write(data);stream.flush();os.fsync(stream.fileno())
   retained,tm=read(target,64*1024**2);require(retained==data,"selected whole readback")
   rows.append({"member":name,"path":str(target),"bytes":len(data),"sha256":row["sha256"],"CRC":row["CRC"],"metadata":tm})
 require(metadata(os.fstat(f.fileno()))==before==metadata((ROOT/"app.evidence.original.zip").lstat()),"whole archive custody unchanged")
result={"schema":"app9-selected-whole-originals-v1","status":"PASS","admission":admission,"archiveMetadataBefore":before,"archiveMetadataAfter":before,"rows":rows,"childrenStarted":0,"artifactDownloads":0,"allOriginalsUnchanged":True,"elapsedSeconds":time.monotonic()-START}
raw=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode()
fd=os.open(out/"custody.json",os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as stream:stream.write(raw)
print(json.dumps({"status":"PASS","files":len(rows),"selectedBytes":sum(r["bytes"] for r in rows),"receipt":{"path":str(out/"custody.json"),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()},"elapsedSeconds":result["elapsedSeconds"]}))

