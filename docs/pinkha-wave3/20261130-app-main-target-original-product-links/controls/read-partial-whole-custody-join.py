import os,sys,stat,time,json,hashlib,pathlib,resource,ctypes,signal,re
sys.dont_write_bytecode=True
S=json.loads("{\"root\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1\",\"receipt\":{\"bytes\":4603,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1/receipt.json\",\"sha256\":\"0b716641583fcc7e14d9af8a110756b84490b33905f748207dffac802fc6dc50\"},\"index\":{\"bytes\":170173,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1/selected-members.original.json\",\"sha256\":\"14c4dc644758e8cec44b2d32697621fe1adc4c89ccf00910200804e860a908f3\"},\"diagnosis\":{\"bytes\":231786,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1/diagnosis.original.json\",\"sha256\":\"1205447e048596d99a17291e60c24c3aafa6899f8c9a404ddbe5f4636aec3bb8\"},\"log\":{\"CRC\":3466473781,\"archiveMember\":\"commands/app/original.log\",\"bytes\":13196533,\"compressedBytes\":657746,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1/member-0014.original\",\"sha256\":\"317bc5959647be6c2922d4dbdfde40af01dbb1a6419dc93207f7e9033df187a9\",\"wholeMemberCRCVerified\":true},\"admissionBytes\":2315255808,\"liveBytes\":2281701376,\"memoryBytes\":1073741824,\"deadlineSeconds\":45,\"readCap\":33554432,\"outputCap\":196608}")
START=time.monotonic();ROOT=pathlib.Path(S["root"]);reads=[];used=0
def require(value,message):
 if not value:raise ValueError(message)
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
def meta(st):
 return {k:str(getattr(st,k)) for k in ("st_dev","st_ino","st_mode","st_nlink","st_uid","st_gid","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns","st_blocks")}
def live():
 require(time.monotonic()-START<S["deadlineSeconds"],"finite causal original read")
 v=os.statvfs(ROOT)
 require(v.f_bavail*v.f_frsize>=S["liveBytes"],"original causal read floor")
def whole(ref):
 global used
 live();p=pathlib.Path(ref["path"])
 require(p.parent in (ROOT,pathlib.Path("/Users/m1/builds/pinkha-current-app-run-46353993787-20261130-1")) and p.resolve()==p,"exact two separately retained original roots")
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW);st=os.fstat(fd);before=meta(st)
 require(stat.S_ISREG(st.st_mode) and st.st_nlink==1 and (st.st_uid,st.st_gid)==(501,20) and stat.S_IMODE(st.st_mode)==0o600 and st.st_size==ref["bytes"] and before==meta(p.lstat()),"exact selected original metadata")
 require(used+st.st_size<=S["readCap"],"finite original total read")
 with os.fdopen(fd,"rb") as f:
  body=f.read(st.st_size+1)
  require(len(body)==ref["bytes"] and hashlib.sha256(body).hexdigest()==ref["sha256"],"whole selected original SHA")
  require(meta(os.fstat(f.fileno()))==before and meta(p.lstat())==before,"all original metadata unchanged")
 used+=len(body);reads.append({"ref":ref,"metadataBefore":before,"metadataAfter":before})
 return body
memory=mac_memory();v=os.statvfs(ROOT)
admission={"at":time.time(),"freeBytes":v.f_bavail*v.f_frsize,"requiredFreeBytes":S["admissionBytes"],"availableMemoryBytes":memory["availableBytes"],"requiredMemoryBytes":S["memoryBytes"]}
print(json.dumps({"admission":admission},sort_keys=True),flush=True)
require(admission["freeBytes"]>=S["admissionBytes"] and memory["availableBytes"]>=S["memoryBytes"],"finite original causal read admission")
signal.alarm(S["deadlineSeconds"])

R=json.loads("{\"fullReceipt\":{\"bytes\":1786,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-20261130-1/receipt.json\",\"sha256\":\"d812adb764f336634bb2feba0a7b550eaa7acba8477793d378de9360d7f1705b\"},\"fullIndex\":{\"bytes\":174641,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-20261130-1/app.zip-members.original.json\",\"sha256\":\"50ab4c6420154a19cac20c7f388045af9d808245f147745cbece8fcdd258795d\"},\"rangeReceipt\":{\"bytes\":4603,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1/receipt.json\",\"sha256\":\"0b716641583fcc7e14d9af8a110756b84490b33905f748207dffac802fc6dc50\"},\"rangeIndex\":{\"bytes\":170173,\"mode\":384,\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-causal-range-20261130-1/selected-members.original.json\",\"sha256\":\"14c4dc644758e8cec44b2d32697621fe1adc4c89ccf00910200804e860a908f3\"}}")

full_receipt=whole(R["fullReceipt"]);full_index=whole(R["fullIndex"])
range_receipt=whole(R["rangeReceipt"]);range_index=whole(R["rangeIndex"])
fi=json.loads(full_index);ri=json.loads(range_index)
fm={r["path"]:r for r in fi["members"]}
joins=[]
for r in ri["members"]:
 a=fm[r["archiveMember"]]
 require((r["bytes"],r["sha256"],r["CRC"])==(a["bytes"],a["sha256"],a["CRC"]),"whole range original equals whole-ZIP member")
 joins.append({"path":r["archiveMember"],"bytes":r["bytes"],"sha256":r["sha256"],"CRC":r["CRC"]})
join_bytes=(json.dumps(joins,sort_keys=True,separators=(",",":"))+"\n").encode()
out={"schema":"pinkha-app5-partial-to-whole-original-custody-join-v1","status":"PASS_ALL_SELECTED_ORIGINALS_IDENTICAL_TO_WHOLE_ZIP","admission":admission,"fullReceipt":{"ref":R["fullReceipt"],"text":full_receipt.decode()},"rangeReceipt":{"ref":R["rangeReceipt"],"text":range_receipt.decode()},"fullIndex":R["fullIndex"],"rangeIndex":R["rangeIndex"],"fullMemberCount":len(fm),"selectedMemberCount":len(joins),"selectedWholeBytes":sum(r["bytes"] for r in joins),"joinCanonicalBytes":len(join_bytes),"joinCanonicalSHA256":hashlib.sha256(join_bytes).hexdigest(),"compilerLog":fm["commands/app/original.log"],"allMetadataUnchanged":True,"reads":reads,"childrenStarted":0,"downloads":0,"targetFilesCreated":0,"elapsedSeconds":time.monotonic()-START,"freeAfter":os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize}
encoded=json.dumps(out,sort_keys=True,separators=(",",":"))
require(len(encoded.encode())<=24000,"bounded complete custody join response")
print(encoded,flush=True)
