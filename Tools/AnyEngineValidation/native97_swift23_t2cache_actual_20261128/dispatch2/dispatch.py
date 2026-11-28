import os,sys,stat,hashlib,json,time
from pathlib import Path

# Dispatch 2 is separately authorized. Dispatch 1 remains an exact zero-output FAIL.
PRIOR_TERMINAL_RAW="{\"status\": \"FAIL\", \"receipt\": null, \"errors\": [{\"type\": \"RuntimeError\", \"message\": \"unchanged memory admission before output creation\"}], \"completionErrors\": [], \"ownedOutputCreated\": false, \"ownedBuildCreated\": false, \"allOwnedGroupsPositivelyAbsent\": true}"
PRIOR_TOOL_RAW="{\"ok\":true,\"job\":{\"id\":\"job_4e81a5045987\",\"type\":\"job_result\",\"source\":\"exec@host_299cf75f6b338ecd\",\"severity\":\"warning\",\"tool\":\"exec\",\"host\":\"host_299cf75f6b338ecd\",\"status\":\"failed\",\"exit_code\":1,\"created_at\":1795891377.1607294,\"started_at\":\"2026-11-28T18:42:57.260337+00:00\",\"finished_at\":\"2026-11-28T18:42:57.380089+00:00\",\"duration_s\":0.12,\"error\":null,\"output_truncated\":false,\"timeout_s\":2550,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"status\\\": \\\"FAIL\\\", \\\"receipt\\\": null, \\\"errors\\\": [{\\\"type\\\": \\\"RuntimeError\\\", \\\"message\\\": \\\"unchanged memory admission before output creation\\\"}], \\\"completionErrors\\\": [], \\\"ownedOutputCreated\\\": false, \\\"ownedBuildCreated\\\": false, \\\"allOwnedGroupsPositivelyAbsent\\\": true}\"}}"
SOURCE_PATH="/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/qualify_native97.py"
ABSENT_PATHS=["/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9","/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127","/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2","/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127"]
CACHE_PATH="/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
CACHE_OWNER=[2064,168240,16832,0,0]
MEMORY_FLOOR=3221225472
MEMORY_RESERVE=134217728
ROOT_FLOOR=2281701376
DEV_FLOOR=1577058304
started=time.monotonic()
observation={"schema":"pinkha-e-native9-dispatch2-v1","status":"FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION","nativeControllerEntered":False,"newOutputCreatedByDispatcher":False,"newBuildCreatedByDispatcher":False,"childProcessesCreatedByDispatcher":0,"priorJob":"job_4e81a5045987","priorTerminalGit":"603e4f644869d5dc5fff0cde3c56203dff2596f6","priorTerminalSHA256":"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948","priorToolGit":"be43d66dcc6568c4fe3ffef6463bf03110382d71","priorToolSHA256":"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b","errors":[]}
def require(condition,message):
 if not condition:raise RuntimeError(message)
def identity(value):
 return (value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_gid,value.st_nlink,value.st_size,value.st_atime_ns,value.st_mtime_ns,value.st_ctime_ns)
def physical_parents(path):
 current=Path("/")
 for part in path.parts[1:-1]:
  current=current/part
  require(stat.S_ISDIR(current.lstat().st_mode),"declared physical directory parent: "+str(current))
try:
 require(os.geteuid()==0 and os.uname().nodename=="torah-social","authorized Oracle identity")
 require(hashlib.sha256(PRIOR_TERMINAL_RAW.encode()).hexdigest()=="2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948","exact prior terminal bytes")
 require(hashlib.sha256(PRIOR_TOOL_RAW.encode()).hexdigest()=="b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b","exact prior tool bytes")
 prior=json.loads(PRIOR_TERMINAL_RAW)
 tool=json.loads(PRIOR_TOOL_RAW)
 require(tool["job"]["id"]=="job_4e81a5045987" and tool["job"]["output"]==PRIOR_TERMINAL_RAW and tool["job"]["exit_code"]==1,"separate actual prior failed invocation")
 require(prior["status"]=="FAIL" and prior["receipt"] is None and prior["ownedOutputCreated"] is False and prior["ownedBuildCreated"] is False and prior["allOwnedGroupsPositivelyAbsent"] is True and prior["completionErrors"]==[] and prior["errors"]==[{"type":"RuntimeError","message":"unchanged memory admission before output creation"}],"prior failure admits no output-name reuse unless fresh absence also holds")
 path=Path(SOURCE_PATH)
 physical_parents(path)
 before=path.lstat()
 require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode)==0o600 and before.st_uid==before.st_gid==0 and before.st_nlink==1 and before.st_size==184363,"exact installed native controller identity")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  require(identity(os.fstat(fd))==identity(before),"native source fd full identity")
  parts=[];total=0
  while total<=184363:
   part=os.read(fd,min(65536,184364-total))
   if not part:break
   parts.append(part);total+=len(part)
  source=b"".join(parts)
  require(len(source)==184363 and hashlib.sha256(source).hexdigest()=="f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3","exact reviewed native controller whole pin")
  require(identity(os.fstat(fd))==identity(before)==identity(path.lstat()),"native source full identity unchanged")
 finally:os.close(fd)
 observation["sourceSHA256"]="f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3"
 observation["sourceBytes"]=len(source)
 observation["sourceIdentity"]=dict(zip(("device","inode","mode","uid","gid","nlink","bytes","atimeNS","mtimeNS","ctimeNS"),identity(before)))
 cache=Path(CACHE_PATH)
 physical_parents(cache)
 cache_stat=cache.lstat()
 require(stat.S_ISDIR(cache_stat.st_mode) and [cache_stat.st_dev,cache_stat.st_ino,cache_stat.st_mode,cache_stat.st_uid,cache_stat.st_gid]==CACHE_OWNER,"exact selected T2 directory owner")
 observation["cacheOwner"]=CACHE_OWNER
 observation["absentPaths"]=[]
 for name in ABSENT_PATHS:
  candidate=Path(name);physical_parents(candidate)
  try:candidate.lstat()
  except FileNotFoundError:pass
  else:raise RuntimeError("preserve existing runtime/build path: "+name)
  observation["absentPaths"].append(name)
 root_fs=os.statvfs("/")
 dev_fs=os.statvfs("/mnt/development")
 observation["rootFreeBytes"]=root_fs.f_bavail*root_fs.f_frsize
 observation["developmentFreeBytes"]=dev_fs.f_bavail*dev_fs.f_frsize
 require(observation["rootFreeBytes"]>ROOT_FLOOR,"unchanged native ROOT admission")
 require(observation["developmentFreeBytes"]>DEV_FLOOR,"unchanged native DEV admission")
 sys.argv=json.loads("[\"/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/qualify_native97.py\",\"--root\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\",\"--source-receipt\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/receipt.json\",\"--source-receipt-sha\",\"e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a\",\"--module-receipt-sha\",\"2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20\",\"--historical-custody-sha\",\"3fc3a93c7bcb799b11618f77af13c5c56d81c7f74a04afc67f208bda02c84f38\",\"--source-completion-sha\",\"7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c\"]")
 scope={"__name__":"__main__","__file__":str(path),"__package__":None}
 # This is the final external sample. There is no wait, loop, target import or
 # separate process between the reserve check and the unchanged native entry.
 with open("/proc/meminfo","rb") as memory_file:memory_raw=memory_file.read(16385)
 require(len(memory_raw)<=16384,"bounded MemAvailable metadata")
 memory_rows=[line.split() for line in memory_raw.splitlines() if line.startswith(b"MemAvailable:")]
 require(len(memory_rows)==1 and len(memory_rows[0])==3 and memory_rows[0][0]==b"MemAvailable:" and memory_rows[0][1].isdigit() and memory_rows[0][2]==b"kB","one exact MemAvailable value")
 observation["memAvailableBytes"]=int(memory_rows[0][1])*1024
 observation["requiredMemoryBytes"]=MEMORY_FLOOR+MEMORY_RESERVE
 observation["originalMemoryFloorBytes"]=MEMORY_FLOOR
 observation["additionalDispatcherReserveBytes"]=MEMORY_RESERVE
 observation["observedUTC"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
 observation["dispatchReadSeconds"]=time.monotonic()-started
 require(observation["dispatchReadSeconds"]<10,"bounded no-wait dispatch preparation")
 require(observation["memAvailableBytes"]>=MEMORY_FLOOR+MEMORY_RESERVE,"original memory floor plus 128 MiB immediate dispatcher reserve")
 observation["status"]="PASS_DISPATCH2_PRECHECK_NATIVE_RESULT_PENDING"
 print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)
except BaseException as error:
 observation["errors"].append({"type":type(error).__name__,"message":str(error)})
 print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)
 raise SystemExit(1)
# The original runner owns every full-source/custody/resource/child/output check.
# No dispatcher policy is installed into it and no automatic retry is possible.
exec(compile(source,str(path),"exec"),scope,scope)
