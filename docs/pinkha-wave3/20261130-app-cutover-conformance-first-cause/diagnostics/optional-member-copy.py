import os,sys,stat,time,json,hashlib,zipfile,pathlib,resource,ctypes,signal
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1\",\"archive\":{\"path\":\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1/app.evidence.original.zip\",\"bytes\":444983445,\"sha256\":\"7ddf2dd2ffcb8e5907f7ef03a008e91d0090932b5bf230d47be33de907083abe\"},\"index\":{\"name\":\"app.zip-members.original.json\",\"bytes\":174625,\"sha256\":\"7d217ff488e5112aeee15698b01423f60c55804066284e06734feb3a465a63be\"},\"members\":[\"failure.json\",\"commands/app/command.json\",\"commands/app/original.log\",\"commands/app/process-exit.json\",\"commands/app/result.json\",\"commands/resolve-current-main56/command.json\",\"commands/resolve-current-main56/original.log\",\"commands/resolve-current-main56/result.json\",\"commands/resolve-current-main56/process-exit.json\",\"main56-resolution-before-compiler.json\",\"main56-checkouts-after-resolve.json\",\"equatable-macro-approval-before-app.json\",\"current-sdk-materialization.json\"],\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"maxSelectedBytes\":8388608,\"ownedCap\":545646741,\"deadline\":40,\"output\":\"first-cause-originals1\"}")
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
a={"at":time.time(),"freeBytes":v.f_bavail*v.f_frsize,"requiredFreeBytes":S["admissionBytes"],"memoryBytes":memory["availableBytes"],"requiredMemoryBytes":S["memoryBytes"]}
print(json.dumps({"admission":a},sort_keys=True),flush=True)
require(a["freeBytes"]>=S["admissionBytes"] and a["memoryBytes"]>=S["memoryBytes"],"original selected evidence custody admission")
signal.alarm(S["deadline"])
fi,ib=opened(ROOT/S["index"]["name"],S["index"]["bytes"])
with fi:
 raw=fi.read(S["index"]["bytes"]+1);require(len(raw)==S["index"]["bytes"] and hashlib.sha256(raw).hexdigest()==S["index"]["sha256"],"original whole index")
 index=json.loads(raw);check_before_after(fi,ROOT/S["index"]["name"],ib)
mapping={r["path"]:r for r in index["members"]}
require(len(mapping)==758 and len(S["members"])==13 and len(set(S["members"]))==13,"finite exact original member selection")
require(sum(mapping[n]["bytes"] for n in S["members"])<=S["maxSelectedBytes"],"bounded original selected bodies")
outRoot=ROOT/S["output"];require(not outRoot.exists() and not outRoot.is_symlink(),"fresh original member custody")
outRoot.mkdir(mode=0o700)
f,before=opened(pathlib.Path(S["archive"]["path"]),S["archive"]["bytes"])
refs=[]
with f:
 h=hashlib.sha256()
 for chunk in iter(lambda:f.read(1024*1024),b""):live();h.update(chunk)
 require(h.hexdigest()==S["archive"]["sha256"],"whole original artifact");f.seek(0)
 with zipfile.ZipFile(f) as z:
  require(len(z.namelist())==758 and set(z.namelist())==set(mapping),"exact original complete names")
  for n in S["members"]:
   live();r=mapping[n];info=z.getinfo(n);require(info.file_size==r["bytes"] and info.CRC==r["CRC"],"original indexed member")
   d=z.read(n);require(len(d)==r["bytes"] and hashlib.sha256(d).hexdigest()==r["sha256"],"whole original selected body")
   leaf=n.replace("/","__");p=outRoot/leaf
   fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
   with os.fdopen(fd,"wb") as w:w.write(d);w.flush();os.fsync(w.fileno())
   rf,rb=opened(p,len(d))
   with rf:require(rf.read()==d,"whole retained original readback");check_before_after(rf,p,rb)
   refs.append({"originalMember":n,"archiveSHA256":S["archive"]["sha256"],"path":str(p),"bytes":len(d),"sha256":r["sha256"],"mode":384,"originalZipMode":r["mode"]})
 check_before_after(f,pathlib.Path(S["archive"]["path"]),before)
require(sum(x.lstat().st_blocks*512 for x in ROOT.iterdir() if x.is_file())+sum(x.lstat().st_blocks*512 for x in outRoot.iterdir())<=S["ownedCap"],"original complete owned allowance unchanged")
result={"schema":"pinkha-current-app-first-cause-originals-custody-v1","status":"PASS_COMPLETE_SELECTED_ORIGINALS_RETAINED_NO_EXECUTION","archive":S["archive"],"index":S["index"],"files":refs,"archiveMetadataBefore":before,"archiveMetadataAfter":before,"indexMetadataBefore":ib,"indexMetadataAfter":ib,"allMetadataUnchanged":True,"childrenStarted":0,"networkRequests":0,"compilerInvocations":0,"sourceFilesChanged":0,"admission":a,"elapsedSeconds":time.monotonic()-START,"freeAfter":os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize}
b=(json.dumps(result,sort_keys=True,indent=2)+"\n").encode();p=outRoot/"receipt.json"
fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
with os.fdopen(fd,"wb") as w:w.write(b);w.flush();os.fsync(w.fileno())
require(p.read_bytes()==b,"whole selected receipt readback")
print(json.dumps({"receipt":{"path":str(p),"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()},"result":result},sort_keys=True),flush=True)
