import os,sys,time,json,pathlib,ctypes
sys.dont_write_bytecode=True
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
ROOT=pathlib.Path("/Users/m1/builds/pinkha-current-app-run-46360703055-20261130-1")
P=json.loads("{\"archiveBytes\":446535398,\"originalCopiesPerArchive\":1,\"selectedOriginalsBudgetBytes\":67108864,\"controlsIndexesReceiptsBudgetBytes\":33554432,\"ownedAllowanceBytes\":547198694,\"liveFloorBytes\":2147483648,\"concurrentReserveBytes\":134217728,\"requiredFreeBytes\":2828900070,\"requiredMemoryBytes\":1610612736}")
v=os.statvfs(ROOT.parent); memory=mac_memory()
r={"schema":"pinkha-current-app-original-artifact-admission-v1","at":time.time(),"root":str(ROOT),"freeBytes":v.f_bavail*v.f_frsize,"memory":memory,"policy":P,"parentPhysical":ROOT.parent.resolve()==ROOT.parent,"rootAbsent":not ROOT.exists() and not ROOT.is_symlink(),"artifactDownloads":0,"childrenStarted":0,"targetFilesCreated":0}
print(json.dumps(r,sort_keys=True),flush=True)
require(r["parentPhysical"] and r["rootAbsent"],"exact fresh evidence namespace")
require(r["freeBytes"]>=P["requiredFreeBytes"] and memory["availableBytes"]>=P["requiredMemoryBytes"],"original artifact intake numeric admission")
