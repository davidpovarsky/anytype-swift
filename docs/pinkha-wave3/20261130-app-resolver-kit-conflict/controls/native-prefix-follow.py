import os,sys,stat,time,json,hashlib,zipfile,pathlib,resource,ctypes,signal,io,struct
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/Users/m1/builds/pinkha-current-app-run-46332579136-20261130-1\",\"archive\":{\"bytes\":443462255,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46332579136-20261130-1/app.evidence.original.zip\",\"sha256\":\"1e8ffcee3988ac24bb0594f78191443588d5e13b41963bd6407950131ba89ae8\"},\"index\":{\"name\":\"app.zip-members.original.json\",\"bytes\":35518,\"sha256\":\"92429a88cbd8ac6d8e28ba5d4e66f12dcd20be48cc10b2d56a19df5086b0fdfa\"},\"rows\":[{\"CRC\":311441218,\"bytes\":23313,\"mode\":33152,\"path\":\"main56-originals/approved-input-specification.json\",\"sha256\":\"f40a85ca81aff02fb0f1dc14a1d1e1ab07c6e30a1e42c2f8d507c15c255d316a\"}],\"inner\":{\"name\":\"input-artifacts/Lib.xcframework.zip\",\"bytes\":202350173,\"sha256\":\"3651d9300744dd5a005f9a0b22576cf4e90628eb7f2d71245f29f0bc840113d1\"},\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"maxSelectedBytes\":65536,\"maxPrefixBytes\":4194304,\"deadline\":40}")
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
  require(set(z.namelist())==set(mapping) and len(z.namelist())==155,"original exact complete member names")
  def whole(n):
   live();r=mapping[n];i=z.getinfo(n);require(i.file_size==r["bytes"] and i.CRC==r["CRC"],"member original metadata")
   d=z.read(n);require(len(d)==r["bytes"] and hashlib.sha256(d).hexdigest()==r["sha256"],"whole original member")
   return d
  require(sum(r["bytes"] for r in S["rows"])<=S["maxSelectedBytes"],"finite original body return")
  for r in S["rows"]:out["rows"].append({"path":r["path"],"bytes":r["bytes"],"sha256":r["sha256"],"text":whole(r["path"]).decode("utf-8")})
  ir=S["inner"];inner=whole(ir["name"]);require(len(inner)==ir["bytes"] and hashlib.sha256(inner).hexdigest()==ir["sha256"],"retained inner native whole ZIP")
  with zipfile.ZipFile(io.BytesIO(inner)) as nz:
   require(len(nz.namelist())==19,"original nineteen native leaves")
   for arch in ("ios-arm64","ios-arm64-simulator"):
    name="Lib.xcframework/"+arch+"/Lib.framework/Lib"
    with nz.open(name) as nf:prefix=nf.read(S["maxPrefixBytes"])
    records=[];base=0
    if prefix[:4] in (b"\xca\xfe\xba\xbe",b"\xca\xfe\xba\xbf"):
     count=struct.unpack_from(">I",prefix,4)[0];require(count==1,"one original slice fat member")
     base=struct.unpack_from(">I",prefix,16)[0] if prefix[:4]==b"\xca\xfe\xba\xbe" else struct.unpack_from(">Q",prefix,16)[0]
    if prefix[base:base+8]==b"!<arch>\n":
     pos=base+8
     while pos+60<=len(prefix) and len(records)<8:
      head=prefix[pos:pos+60];require(head[58:60]==b"\x60\n","bounded ar header")
      size=int(head[48:58].decode().strip());label=head[:16].decode().strip();body=pos+60
      if label.startswith("#1/"):extra=int(label[3:]);label=prefix[body:body+extra].decode(errors="replace").rstrip("\0");body+=extra
      magic=prefix[body:body+4];item={"archiveMember":label,"memberBytes":size,"offset":body,"magic":magic.hex()}
      if magic in (b"\xcf\xfa\xed\xfe",b"\xce\xfa\xed\xfe",b"\xfe\xed\xfa\xcf",b"\xfe\xed\xfa\xce"):
       endian="<" if magic[:1] in (b"\xcf",b"\xce") else ">";is64=magic in (b"\xcf\xfa\xed\xfe",b"\xfe\xed\xfa\xcf")
       nc,sz=struct.unpack_from(endian+"II",prefix,body+16);q=body+(32 if is64 else 28);require(q+sz<=len(prefix),"bounded complete first Mach-O load commands")
       loads=[]
       for _ in range(nc):
        cmd,cs=struct.unpack_from(endian+"II",prefix,q);require(cs>=8 and q+cs<=len(prefix),"bounded load")
        if cmd==0x32:
         platform,minos,sdk,ntools=struct.unpack_from(endian+"IIII",prefix,q+8);loads.append({"command":"LC_BUILD_VERSION","platform":platform,"minos":[minos>>16,(minos>>8)&255,minos&255],"sdk":[sdk>>16,(sdk>>8)&255,sdk&255]})
        if cmd in (0x24,0x25,0x2f,0x30):
         version,sdk=struct.unpack_from(endian+"II",prefix,q+8);loads.append({"command":hex(cmd),"version":[version>>16,(version>>8)&255,version&255],"sdk":[sdk>>16,(sdk>>8)&255,sdk&255]})
        q+=cs
       item["deploymentLoadCommands"]=loads;records.append(item);break
      records.append(item);pos+=60+size+(size&1)
    out["nativePrefix"].append({"path":name,"bytesRead":len(prefix),"sha256":hashlib.sha256(prefix).hexdigest(),"prefix16Hex":prefix[:16].hex(),"fatOffset":base,"members":records})
  del inner
 check_before_after(f,pathlib.Path(S["archive"]["path"]),before)
out.update(status="PASS_EXISTING_ORIGINALS_READ_ONLY",archiveMetadataBefore=before,archiveMetadataAfter=before,indexMetadataBefore=ib,indexMetadataAfter=ib,allMetadataUnchanged=True,elapsedSeconds=time.monotonic()-START,freeAfter=os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,peakResidentBytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print(json.dumps(out,sort_keys=True,separators=(",",":")),flush=True)
