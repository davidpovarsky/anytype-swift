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
 require(p.parent==ROOT and p.resolve()==p,"exact already retained original leaf")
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
receipt=json.loads(whole(S["receipt"]));index=json.loads(whole(S["index"]));mapping={x["archiveMember"]:x for x in index["members"]}
log=whole(S["log"]);lines=log.decode("utf-8").splitlines()
app={}
for n in ("commands/app/command.json","commands/app/process-exit.json","commands/app/result.json"):
 app[n]={"ref":mapping[n],"body":whole(mapping[n]).decode("utf-8")}
failure=json.loads(whole(mapping["failure.json"]))
results=[]
for n in sorted(mapping):
 if re.fullmatch(r"commands/[^/]+/result.json",n):
  item=json.loads(whole(mapping[n]))
  results.append({"name":n,"keys":sorted(item),"body":item})
def row(i):
 line=lines[i]
 return {"line":i+1,"text":line} if len(line.encode())<=16384 else {"line":i+1,"textOmitted":True,"bytes":len(line.encode()),"sha256":hashlib.sha256(line.encode()).hexdigest(),"prefix":line[:300]}
linker=[]
for i,line in enumerate(lines):
 if (line.startswith(("ld:","Undefined symbols","duplicate symbol","clang: error:")) and "warning:" not in line.lower()) or ("linker command failed" in line) or ("symbol(s) not found" in line):
  linker.append(row(i))
last=[]
for i in range(max(0,len(lines)-300),len(lines)):
 last.append(row(i))
failure_selected={k:v for k,v in failure.items() if k!="commands"}
if len(json.dumps(failure_selected).encode())>32768:failure_selected={"keys":sorted(failure),"largeFields":[{"key":k,"bytes":len(json.dumps(v).encode())} for k,v in failure.items() if k!="commands"],"error":failure.get("error"),"status":failure.get("status")}
result_summary=[]
for r in results:
 b=r["body"]
 result_summary.append({"name":r["name"],"keys":r["keys"],"status":b.get("status"),"exitCode":b.get("exitCode"),"ownedGroupAbsent":b.get("ownedGroupAbsent"),"allKnownGroupsClosed":b.get("allKnownGroupsClosed"),"allGroupsClosed":b.get("allGroupsClosed"),"cleanup":b.get("cleanup"),"outcome":b.get("outcome")})
out={"schema":"pinkha-app5-retained-linker-original-read-v1","status":"PASS_READ_ONLY","admission":admission,"receiptOriginal":receipt,"appOriginals":app,"failureKeys":sorted(failure),"failureNonCommands":failure_selected,"failureCommandsType":type(failure.get("commands")).__name__,"failureCommandCount":len(failure.get("commands",[])),"finalResults":result_summary,"linkerDiagnostics":linker,"tail":last,"wholeLog":S["log"],"lineCount":len(lines),"readWholeOriginalBytes":used,"allMetadataUnchanged":True,"childrenStarted":0,"downloads":0,"targetFilesCreated":0,"elapsedSeconds":time.monotonic()-START,"freeAfter":os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize,"peakResidentBytes":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
out["readMetadata"]=reads[:8]

# Emit a bounded semantic census; all full member bytes remain unchanged on disk.
blocks=[]
for i,line in enumerate(lines):
 if "Undefined symbols for architecture" in line:
  end=next((j for j in range(i+1,len(lines)) if "symbol(s) not found" in lines[j]),len(lines)-1)
  symbols=[];active=None
  for j in range(i+1,end):
   text=lines[j]
   if text.startswith('  "') and text.endswith(", referenced from:"):
    active={"line":j+1,"symbol":text,"referenceCount":0,"firstReference":None};symbols.append(active)
   elif active is not None and text.strip():
    active["referenceCount"]+=1
    if active["firstReference"] is None:active["firstReference"]={"line":j+1,"text":text}
  blocks.append({"startLine":i+1,"endLine":end+1,"header":line,"symbols":symbols,"fullBlockBytes":len(("\n".join(lines[i:end+1])+"\n").encode()),"fullBlockSHA256":hashlib.sha256(("\n".join(lines[i:end+1])+"\n").encode()).hexdigest()})
closure=[{"name":r["name"],"status":r["body"].get("status"),"exitCode":r["body"].get("exitCode"),"ownedGroupAbsent":r["body"].get("ownedGroupAbsent"),"cleanupErrors":r["body"].get("cleanupErrors"),"termination":r["body"].get("termination"),"controllerError":r["body"].get("controllerError")} for r in results]
out={"schema":"pinkha-app5-retained-linker-compact-census-v1","status":"PASS_READ_ONLY","admission":admission,"wholeLog":S["log"],"linkerDiagnostics":linker,"linkerBlocks":blocks,"failureNonCommands":failure_selected,"finalResultClosure":{"total":len(closure),"passExit0":sum(r["status"]=="PASS_EXIT_0" and r["exitCode"]==0 for r in closure),"allOwnedGroupsAbsent":all(r["ownedGroupAbsent"] is True for r in closure),"allCleanupErrorsEmpty":all(r["cleanupErrors"]==[] for r in closure),"allTerminationsEmpty":all(r["termination"]==[] for r in closure),"exceptions":[r for r in closure if r["exitCode"]!=0 or r["ownedGroupAbsent"] is not True or r["cleanupErrors"] or r["termination"] or r["controllerError"]]},"allMetadataUnchanged":True,"childrenStarted":0,"downloads":0,"targetFilesCreated":0,"elapsedSeconds":time.monotonic()-START,"freeAfter":os.statvfs(ROOT).f_bavail*os.statvfs(ROOT).f_frsize}

encoded=json.dumps(out,sort_keys=True,separators=(",",":"))
require(len(encoded.encode())<=48000,"bounded complete compact linker output")
print(encoded,flush=True)
