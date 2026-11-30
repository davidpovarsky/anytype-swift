import os,sys,stat,time,json,hashlib,zipfile,pathlib,resource,ctypes,signal,io,struct
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/Users/m1/builds/pinkha-current-app-run-46349827990-20261130-1\",\"archive\":{\"bytes\":446027128,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46349827990-20261130-1/app.evidence.original.zip\",\"sha256\":\"a5a8ded33a7f16de3605a40c12abd55244533d728bfcc89aa4bf5c8b737089cf\"},\"index\":{\"name\":\"app.zip-members.original.json\",\"bytes\":174637,\"sha256\":\"400534f4abb906f1368acc65f395652ebe6299dac4a76e55e94f69f625d59090\"},\"rows\":[\"commands/app/command.json\",\"commands/app/process-exit.json\",\"commands/app/result.json\",\"current-sdk-materialization.json\",\"equatable-macro-approval-before-app.json\",\"main56-resolution-before-compiler.json\",\"native-original-identity.json\"],\"log\":\"commands/app/original.log\",\"failure\":\"failure.json\",\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"maxSelectedBytes\":65536,\"maxLogBytes\":33554432,\"deadline\":40}")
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
S["rows"]=[mapping[name] for name in S["rows"]]
S["log"]=mapping[S["log"]];S["failure"]=mapping[S["failure"]]
f,before=opened(pathlib.Path(S["archive"]["path"]),S["archive"]["bytes"])
out={"schema":"pinkha-current-app4-compiled-input-row-join-v1","admission":admission,"snapshots":[],"originals":[],"childrenStarted":0,"archiveDownloads":0,"targetFilesCreated":0}
names=("Anytype/Sources/Pinkha/AI/Write/PinkhaHanlinSaveMessageRunner.swift","Anytype.xcodeproj/project.pbxproj")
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
  for n in ("source-before.json","source-after-resolve.json"):
   data=whole(n);value=json.loads(data);require(isinstance(value.get("files"),dict),"whole original source snapshot fields")
   selected={name:value["files"][name] for name in names}
   require("Tools/Hanlin/source.json" not in value["files"],"literal first-read absent Tools pin observation changed")
   out["snapshots"].append({"member":n,"original":mapping[n],"sourceCommit":value.get("sourceCommit"),"keys":sorted(value),"selected":selected,"completeFileCount":len(value["files"])})
  for n in ("source-contract.json","current-module-trees.json"):
   data=whole(n);require(len(data)<=32768,"bounded complete source proof")
   out["originals"].append({"member":n,"original":mapping[n],"text":data.decode("utf-8")})
 check_before_after(f,pathlib.Path(S["archive"]["path"]),before)
out.update(status="PASS_WHOLE_ORIGINAL_COMPILER_SOURCE_ROWS",allMetadataUnchanged=True,archiveMetadataBefore=before,archiveMetadataAfter=before,indexMetadataBefore=ib,indexMetadataAfter=ib,elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
encoded=json.dumps(out,sort_keys=True,separators=(",",":"));require(len(encoded.encode())<=49152,"finite source proof return")
print(encoded,flush=True)
