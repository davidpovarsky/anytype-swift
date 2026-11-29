import os,sys,stat,hashlib,json,time
from pathlib import Path

# Native11: same-PID exact source/origin admission after independent readiness.
# Original Native9 and Native10 failures remain immutable and grant no acceptance.
# Fresh Native11/Swift4 paths and the separate read-only failed lower are mandatory.
PRIOR_TERMINAL_RAW="{\"status\": \"FAIL\", \"receipt\": null, \"errors\": [{\"type\": \"RuntimeError\", \"message\": \"unchanged memory admission before output creation\"}], \"completionErrors\": [], \"ownedOutputCreated\": false, \"ownedBuildCreated\": false, \"allOwnedGroupsPositivelyAbsent\": true}"
PRIOR_TOOL_RAW="{\"ok\":true,\"job\":{\"id\":\"job_4e81a5045987\",\"type\":\"job_result\",\"source\":\"exec@host_299cf75f6b338ecd\",\"severity\":\"warning\",\"tool\":\"exec\",\"host\":\"host_299cf75f6b338ecd\",\"status\":\"failed\",\"exit_code\":1,\"created_at\":1795891377.1607294,\"started_at\":\"2026-11-28T18:42:57.260337+00:00\",\"finished_at\":\"2026-11-28T18:42:57.380089+00:00\",\"duration_s\":0.12,\"error\":null,\"output_truncated\":false,\"timeout_s\":2550,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"status\\\": \\\"FAIL\\\", \\\"receipt\\\": null, \\\"errors\\\": [{\\\"type\\\": \\\"RuntimeError\\\", \\\"message\\\": \\\"unchanged memory admission before output creation\\\"}], \\\"completionErrors\\\": [], \\\"ownedOutputCreated\\\": false, \\\"ownedBuildCreated\\\": false, \\\"allOwnedGroupsPositivelyAbsent\\\": true}\"}}"
PRIOR2_TERMINAL_RAW="{\"absentPaths\": [\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\", \"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\", \"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\", \"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\"], \"additionalDispatcherReserveBytes\": 134217728, \"cacheOwner\": [2064, 168240, 16832, 0, 0], \"childProcessesCreatedByDispatcher\": 0, \"developmentFreeBytes\": 8413978624, \"dispatchReadSeconds\": 0.003634100779891014, \"errors\": [{\"message\": \"original memory floor plus 128 MiB immediate dispatcher reserve\", \"type\": \"RuntimeError\"}], \"memAvailableBytes\": 2800517120, \"nativeControllerEntered\": false, \"newBuildCreatedByDispatcher\": false, \"newOutputCreatedByDispatcher\": false, \"observedUTC\": \"2026-11-28T18:53:38Z\", \"originalMemoryFloorBytes\": 3221225472, \"priorJob\": \"job_4e81a5045987\", \"priorTerminalGit\": \"603e4f644869d5dc5fff0cde3c56203dff2596f6\", \"priorTerminalSHA256\": \"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\", \"priorToolGit\": \"be43d66dcc6568c4fe3ffef6463bf03110382d71\", \"priorToolSHA256\": \"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\", \"requiredMemoryBytes\": 3355443200, \"rootFreeBytes\": 3838357504, \"schema\": \"pinkha-e-native9-dispatch2-v1\", \"sourceBytes\": 184363, \"sourceIdentity\": {\"atimeNS\": 1795891404148045745, \"bytes\": 184363, \"ctimeNS\": 1795891173332710220, \"device\": 2064, \"gid\": 0, \"inode\": 960301, \"mode\": 33152, \"mtimeNS\": 1795891173332710220, \"nlink\": 1, \"uid\": 0}, \"sourceSHA256\": \"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\", \"status\": \"FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION\"}"
PRIOR2_TOOL_RAW="{\"ok\":true,\"job\":{\"id\":\"job_cbd7047e92eb\",\"type\":\"job_result\",\"source\":\"exec@host_299cf75f6b338ecd\",\"severity\":\"warning\",\"tool\":\"exec\",\"host\":\"host_299cf75f6b338ecd\",\"status\":\"failed\",\"exit_code\":1,\"created_at\":1795892018.2397838,\"started_at\":\"2026-11-28T18:53:38.330194+00:00\",\"finished_at\":\"2026-11-28T18:53:38.435200+00:00\",\"duration_s\":0.11,\"error\":null,\"output_truncated\":false,\"timeout_s\":2550,\"read\":false,\"notified\":{\"telegram\":null,\"resend\":null},\"notify_spec\":{},\"output\":\"{\\\"absentPaths\\\": [\\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\\\", \\\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\\\", \\\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\\\", \\\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\\\"], \\\"additionalDispatcherReserveBytes\\\": 134217728, \\\"cacheOwner\\\": [2064, 168240, 16832, 0, 0], \\\"childProcessesCreatedByDispatcher\\\": 0, \\\"developmentFreeBytes\\\": 8413978624, \\\"dispatchReadSeconds\\\": 0.003634100779891014, \\\"errors\\\": [{\\\"message\\\": \\\"original memory floor plus 128 MiB immediate dispatcher reserve\\\", \\\"type\\\": \\\"RuntimeError\\\"}], \\\"memAvailableBytes\\\": 2800517120, \\\"nativeControllerEntered\\\": false, \\\"newBuildCreatedByDispatcher\\\": false, \\\"newOutputCreatedByDispatcher\\\": false, \\\"observedUTC\\\": \\\"2026-11-28T18:53:38Z\\\", \\\"originalMemoryFloorBytes\\\": 3221225472, \\\"priorJob\\\": \\\"job_4e81a5045987\\\", \\\"priorTerminalGit\\\": \\\"603e4f644869d5dc5fff0cde3c56203dff2596f6\\\", \\\"priorTerminalSHA256\\\": \\\"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948\\\", \\\"priorToolGit\\\": \\\"be43d66dcc6568c4fe3ffef6463bf03110382d71\\\", \\\"priorToolSHA256\\\": \\\"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b\\\", \\\"requiredMemoryBytes\\\": 3355443200, \\\"rootFreeBytes\\\": 3838357504, \\\"schema\\\": \\\"pinkha-e-native9-dispatch2-v1\\\", \\\"sourceBytes\\\": 184363, \\\"sourceIdentity\\\": {\\\"atimeNS\\\": 1795891404148045745, \\\"bytes\\\": 184363, \\\"ctimeNS\\\": 1795891173332710220, \\\"device\\\": 2064, \\\"gid\\\": 0, \\\"inode\\\": 960301, \\\"mode\\\": 33152, \\\"mtimeNS\\\": 1795891173332710220, \\\"nlink\\\": 1, \\\"uid\\\": 0}, \\\"sourceSHA256\\\": \\\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\\\", \\\"status\\\": \\\"FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION\\\"}\"}}"
RESOURCE_INPUTS=[{"kind":"custody","path":"/mnt/development/projects/evidence/pinkha-w1-generated-ram-custody-20261128-attempt2/CUSTODY.json","bytes":4038483,"sha256":"175a9df7229080d73826061235ad72ae737f812c768ad16eed179f508d05dcd1","owner":[2064,964791,16832,0,0]},{"kind":"retirement","path":"/mnt/development/projects/evidence/pinkha-w1-generated-ram-retirement-20261128-attempt1/result.json","bytes":1463248,"sha256":"8c6d04df0d32e76b867dc6d7272352079cd4f285d0904cebdc7d0b7c0fe2eaa9","owner":[2064,970400,16832,0,0]}]
RETIRED_RAM_PATHS=["/run/pinkha-w1-structural-component-20261128-attempt1","/run/pinkha-w1-files-queue-component-20261128-attempt1/cache-upper/candidate"]
SOURCE_PATH="/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_native117_native11.py"
NATIVE_SOURCE_BYTES=199348
NATIVE_SOURCE_SHA256="4744b8f607794b414a10b6f77475fc8ac7b9dddd07ba197a5cc8cf9689c5bad2"
ORIGIN_PATH="/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/cache-origin-admission.json"
ORIGIN_PARENT_OWNER=[2064,1101866,16832,0,0]
FAILED_RECEIPT_PATH="/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-plain-lower-admission.json"
FAILED_MANIFEST_PATH="/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed-native10-plain-lower-manifest.json"
FAILED_LIBRARY_SOURCE={"path":"/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/failed_native10_plain_lower.py","gitBlob":"b3d816109a8fa756146eab91c021591069416af6","bytes":80106,"sha256":"03227fbc43d307ba13f99ce5aa5162373a5130a35dbdf579f33c2581c0bb8461"}
ORIGIN_SCHEMA="pinkha-new-plain-go-cache-origin-admission-v3"
ORIGIN_PASS="PASS_READONLY_PLAIN_COPY_BYTE_AND_EXACT_METADATA_ADMISSION_V3"
HISTORICAL_ABSENT_PATHS=["/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9","/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127","/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2","/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127"]
ABSENT_PATHS=["/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11","/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt11-20261127","/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt4","/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt4-20261127"]
CACHE_PATH="/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127"
CACHE_OWNER=[2064,168240,16832,0,0]
MEMORY_FLOOR=3221225472
MEMORY_RESERVE=134217728
ROOT_FLOOR=2281701376
DEV_FLOOR=1577058304
started=time.monotonic()
observation={"schema":"pinkha-e-native11-private-cache-dispatch-v1","status":"FAIL_NATIVE11_PRECHECK_BEFORE_NATIVE_EXECUTION","nativeControllerEntered":False,"newOutputCreatedByDispatcher":False,"newBuildCreatedByDispatcher":False,"childProcessesCreatedByDispatcher":0,"priorJob":"job_4e81a5045987","priorTerminalGit":"603e4f644869d5dc5fff0cde3c56203dff2596f6","priorTerminalSHA256":"2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948","priorToolGit":"be43d66dcc6568c4fe3ffef6463bf03110382d71","priorToolSHA256":"b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b","errors":[]}
def require(condition,message):
 if not condition:raise RuntimeError(message)
def identity(value):
 return (value.st_dev,value.st_ino,value.st_mode,value.st_uid,value.st_gid,value.st_nlink,value.st_size,value.st_atime_ns,value.st_mtime_ns,value.st_ctime_ns)
def physical_parents(path):
 current=Path("/")
 for part in path.parts[1:-1]:
  current=current/part
  require(stat.S_ISDIR(current.lstat().st_mode),"declared physical directory parent: "+str(current))
def read_resource(spec,keep):
 resource_path=Path(spec["path"])
 physical_parents(resource_path)
 directory=resource_path.parent.lstat()
 require([directory.st_dev,directory.st_ino,directory.st_mode,directory.st_uid,directory.st_gid]==spec["owner"],"exact resource receipt directory owner")
 before_resource=resource_path.lstat()
 require(stat.S_ISREG(before_resource.st_mode) and stat.S_IMODE(before_resource.st_mode)==0o600 and before_resource.st_uid==before_resource.st_gid==0 and before_resource.st_nlink==1 and before_resource.st_size==spec["bytes"] and 0<spec["bytes"]<8*1024*1024,"exact bounded resource receipt")
 resource_fd=os.open(resource_path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 digest=hashlib.sha256();size=0;kept=[]
 try:
  require(identity(os.fstat(resource_fd))==identity(before_resource),"resource receipt descriptor identity")
  while size<=spec["bytes"]:
   part=os.read(resource_fd,min(65536,spec["bytes"]+1-size))
   if not part:break
   size+=len(part);digest.update(part)
   if keep:kept.append(part)
  require(size==spec["bytes"] and digest.hexdigest()==spec["sha256"],"complete resource receipt hash")
  require(identity(os.fstat(resource_fd))==identity(before_resource)==identity(resource_path.lstat()),"resource receipt complete metadata unchanged")
 finally:os.close(resource_fd)
 observation.setdefault("resourceInputs",[]).append({"kind":spec["kind"],"path":spec["path"],"bytes":size,"sha256":spec["sha256"],"parentOwner":spec["owner"],"identity":dict(zip(("device","inode","mode","uid","gid","nlink","bytes","atimeNS","mtimeNS","ctimeNS"),identity(before_resource)))})
 return b"".join(kept) if keep else None
try:
 require(os.geteuid()==0 and os.uname().nodename=="torah-social" and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,"authorized isolated Oracle identity")
 require(len(sys.argv)==13 and sys.argv[1::2]==[
  "--plain-cache-origin-bytes","--plain-cache-origin-sha",
  "--failed-cache-lower-receipt-bytes","--failed-cache-lower-receipt-sha",
  "--failed-cache-lower-manifest-bytes","--failed-cache-lower-manifest-sha"],
  "all twelve exact independent origin invocation tokens")
 for index,maximum in ((2,32768),(6,32768),(10,4*1024*1024)):
  require(sys.argv[index].isdecimal() and str(int(sys.argv[index]))==sys.argv[index] and
   0<int(sys.argv[index])<=maximum,"bounded exact independently supplied origin bytes")
 for index in (4,8,12):
  require(len(sys.argv[index])==64 and all(c in "0123456789abcdef" for c in sys.argv[index]),
   "mandatory complete original control SHA256")
 origin_bytes=int(sys.argv[2]);origin_sha=sys.argv[4]
 failed_receipt={"path":FAILED_RECEIPT_PATH,"bytes":int(sys.argv[6]),"sha256":sys.argv[8]}
 failed_manifest={"path":FAILED_MANIFEST_PATH,"bytes":int(sys.argv[10]),"sha256":sys.argv[12]}
 failed_lower={"receipt":failed_receipt,"manifest":failed_manifest}
 observation["preservedNative9Failure"]={"job":"job_c40dbe18daae","status":"failed","exitCode":1,"receiptGit":"22f8b7bdf54f029ba3ef31748046c473e2592be8","receiptBytes":321992,"receiptSHA256":"856fb3189a176103577c1ffb341c5e7196b4bb106e2cbbd6b2d718b320695e85","failureRetained":True,"zeroEffectClaim":False}
 require(hashlib.sha256(PRIOR_TERMINAL_RAW.encode()).hexdigest()=="2a0db371de2a9ea162e5af77f6694fe3c221cd22b4c0346d88bff198b8faa948","exact prior terminal bytes")
 require(hashlib.sha256(PRIOR_TOOL_RAW.encode()).hexdigest()=="b3add96848265fa7a3a506dbdac4e1f7012e36668607f359423ad0cbf3a2a31b","exact prior tool bytes")
 prior=json.loads(PRIOR_TERMINAL_RAW)
 tool=json.loads(PRIOR_TOOL_RAW)
 require(tool["job"]["id"]=="job_4e81a5045987" and tool["job"]["output"]==PRIOR_TERMINAL_RAW and tool["job"]["exit_code"]==1,"separate actual prior failed invocation")
 require(prior["status"]=="FAIL" and prior["receipt"] is None and prior["ownedOutputCreated"] is False and prior["ownedBuildCreated"] is False and prior["allOwnedGroupsPositivelyAbsent"] is True and prior["completionErrors"]==[] and prior["errors"]==[{"type":"RuntimeError","message":"unchanged memory admission before output creation"}],"prior failure admits no output-name reuse unless fresh absence also holds")
 require(hashlib.sha256(PRIOR2_TERMINAL_RAW.encode()).hexdigest()=="fc03a1ef54962ad974b6b8d702837d4ce36cb9df1eaecb8fa6aa1b7bb468652d","exact second terminal bytes")
 require(hashlib.sha256(PRIOR2_TOOL_RAW.encode()).hexdigest()=="c71edf43224a95dacb567c5610cdf926e7b8176a4419c156fccb2063a8283750","exact second tool bytes")
 prior2=json.loads(PRIOR2_TERMINAL_RAW)
 tool2=json.loads(PRIOR2_TOOL_RAW)
 require(tool2["job"]["id"]=="job_cbd7047e92eb" and tool2["job"]["output"]==PRIOR2_TERMINAL_RAW and tool2["job"]["exit_code"]==1 and tool2["job"]["output_truncated"] is False,"separate second actual failed invocation")
 require(prior2["schema"]=="pinkha-e-native9-dispatch2-v1" and prior2["status"]=="FAIL_DISPATCH2_BEFORE_NATIVE_EXECUTION" and prior2["nativeControllerEntered"] is False and prior2["newOutputCreatedByDispatcher"] is False and prior2["newBuildCreatedByDispatcher"] is False and prior2["childProcessesCreatedByDispatcher"]==0,"second refusal had no native/output/build/child effect")
 require(prior2["errors"]==[{"message":"original memory floor plus 128 MiB immediate dispatcher reserve","type":"RuntimeError"}] and prior2["memAvailableBytes"]==2800517120 and prior2["requiredMemoryBytes"]==MEMORY_FLOOR+MEMORY_RESERVE and prior2["absentPaths"]==HISTORICAL_ABSENT_PATHS and prior2["cacheOwner"]==CACHE_OWNER and prior2["sourceSHA256"]=="f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3","exact second memory refusal remains a failure")
 observation["secondPriorJob"]="job_cbd7047e92eb"
 observation["secondPriorTerminalGit"]="05594b56fd93c7a0c5f6e080fcf10b523b7da266"
 observation["secondPriorTerminalSHA256"]="fc03a1ef54962ad974b6b8d702837d4ce36cb9df1eaecb8fa6aa1b7bb468652d"
 observation["secondPriorToolGit"]="ade1abcee022aeb88a5953120d329cd9d3f2b767"
 observation["secondPriorToolSHA256"]="c71edf43224a95dacb567c5610cdf926e7b8176a4419c156fccb2063a8283750"
 require(len(RESOURCE_INPUTS)==2 and sum(item["bytes"] for item in RESOURCE_INPUTS)==5501731,"finite two-resource-record scope")
 read_resource(RESOURCE_INPUTS[0],False)
 retirement_raw=read_resource(RESOURCE_INPUTS[1],True)
 retirement=json.loads(retirement_raw)
 require(retirement["schema"]=="pinkha-generated-ram-retirement-v1" and retirement["status"]=="PASS_EXACT_GENERATED_RAM_RETIRED_AFTER_VERIFIED_CUSTODY","actual completed resource change")
 require(retirement["custodyPath"]==RESOURCE_INPUTS[0]["path"] and retirement["custodyBytes"]==RESOURCE_INPUTS[0]["bytes"] and retirement["custodySHA256"]==RESOURCE_INPUTS[0]["sha256"] and retirement["custodyRootOwner"]==RESOURCE_INPUTS[0]["owner"],"retirement joins whole exact custody manifest")
 require(retirement["sourceRoots"]==RETIRED_RAM_PATHS and retirement["retiredFiles"]==5822 and retirement["retiredDirectories"]==1135 and retirement["retiredLogicalBytes"]==370100158 and retirement["retiredAllocatedFileBytes"]==390639616 and len(retirement["retiredFileInventory"])==5822 and len(retirement["retiredDirectoryInventory"])==1135,"exact two generated cohorts retired")
 for key in ("standaloneByteCustodyNotOverlayRestore","originalOverlayXattrsPreservedInCustodyManifest","originalCohortBeforeAndAfterCopiesVerified","allOriginalRootsAbsent","allCustodyFilesAndMetadataUnchanged"):
  require(retirement[key] is True,"qualified resource result flag "+key)
 for key in ("historicalRuntimeReceiptsModified","accountDataTouched","sharedT2CacheTouched"):
  require(retirement[key] is False,"resource isolation flag "+key)
 for key in ("compilerInvocations","nativeInvocations","processSignals","children"):
  require(retirement[key]==0,"resource operation has no executable workload "+key)
 observation["resourceChange"]={"retirementSHA256":RESOURCE_INPUTS[1]["sha256"],"custodySHA256":RESOURCE_INPUTS[0]["sha256"],"retiredFiles":5822,"retiredDirectories":1135,"retiredAllocatedFileBytes":390639616,"standaloneByteCustodyNotAdmittedCompilerCache":True,"newCompilerOrNativeCredit":False}
 del retirement,retirement_raw
 observation["retiredRAMRootsAbsent"]=[]
 for name in RETIRED_RAM_PATHS:
  retired_path=Path(name);physical_parents(retired_path)
  try:retired_path.lstat()
  except FileNotFoundError:pass
  else:raise RuntimeError("expected retired generated RAM root remains: "+name)
  observation["retiredRAMRootsAbsent"].append(name)
 path=Path(SOURCE_PATH)
 physical_parents(path)
 before=path.lstat()
 require(stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode)==0o600 and before.st_uid==before.st_gid==0 and before.st_nlink==1 and before.st_size==NATIVE_SOURCE_BYTES,"exact installed native controller identity")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  require(identity(os.fstat(fd))==identity(before),"native source fd full identity")
  parts=[];total=0
  while total<=NATIVE_SOURCE_BYTES:
   part=os.read(fd,min(65536,NATIVE_SOURCE_BYTES+1-total))
   if not part:break
   parts.append(part);total+=len(part)
  source=b"".join(parts)
  require(len(source)==NATIVE_SOURCE_BYTES and hashlib.sha256(source).hexdigest()==NATIVE_SOURCE_SHA256,"exact reviewed native controller whole pin")
  require(identity(os.fstat(fd))==identity(before)==identity(path.lstat()),"native source full identity unchanged")
 finally:os.close(fd)
 observation["sourceSHA256"]=NATIVE_SOURCE_SHA256
 observation["sourceBytes"]=len(source)
 observation["sourceIdentity"]=dict(zip(("device","inode","mode","uid","gid","nlink","bytes","atimeNS","mtimeNS","ctimeNS"),identity(before)))
 origin_pin={"path":ORIGIN_PATH,"bytes":origin_bytes,"sha256":origin_sha}
 origin_raw=read_resource(dict(origin_pin,kind="plain-cache-origin",owner=ORIGIN_PARENT_OWNER),True)
 origin=json.loads(origin_raw)
 require(origin["schema"]==ORIGIN_SCHEMA and origin["status"]==ORIGIN_PASS and origin["counts"]=={"before":6513,"after":6513,"hashedBytes":347876210,"hashedFiles":5742},"complete successful exact original byte admission")
 for name in ("all6513CurrentTenFieldsExact","all6513OldNineNonAtimeFieldsExact","all5742WholeFileSHA256Exact","allCurrentCopyMetadataAndXattrsUnchanged","onlyExplicitAtimeTransitionsApplied","inputsBeforeAfterExact"):
  require(origin[name] is True,"required original byte-admission flag "+name)
 require(origin["projectWrites"]==origin["children"]==origin["mountsOrCacheMutations"]==0 and origin["copiedPayloadEmitted"] is False and origin["originalOverlayRestorationClaim"] is False,"original byte admission has no cache mutation or restoration claim")
 observation["originReceipt"]=dict(origin_pin)
 observation["originProducerSource"]=origin["librarySource"]
 observation["originProducerAndCurrentMetadataRecheckedByNativeController"]=False
 del origin,origin_raw
 failed_raw=read_resource(dict(failed_receipt,kind="failed-native10-lower-admission",owner=ORIGIN_PARENT_OWNER),True)
 failed_envelope=json.loads(failed_raw)
 require(type(failed_envelope) is dict and set(failed_envelope)=={"ok","job"} and
  failed_envelope["ok"] is True,"original failed-lower admission job envelope")
 failed_job=failed_envelope["job"]
 require(failed_job["status"]=="succeeded" and type(failed_job["exit_code"]) is int and
  failed_job["exit_code"]==0 and failed_job["error"] is None and
  failed_job["output_truncated"] is False and type(failed_job["timeout_s"]) is int and
  failed_job["timeout_s"]==60 and failed_job["source"]=="script_run@host_299cf75f6b338ecd" and
  failed_job["tool"]=="script_run" and failed_job["host"]=="host_299cf75f6b338ecd",
  "successful original byte-admission job, never provisional candidate alone")
 failed_output=failed_job["output"]
 require(type(failed_output) is str and 0<len(failed_output.encode("utf-8"))<=32768 and
  len(failed_output.splitlines())==1,"one bounded original admission final stdout")
 failed_stdout=json.loads(failed_output)
 require(failed_stdout["schema"]=="pinkha-failed-native10-ordinary-copy-lower-byte-admission-v1" and
  failed_stdout["status"]=="PASS_FAILED_NATIVE10_ORDINARY_COPY_BYTES_AS_READONLY_LOWER_NOT_NATIVE_ACCEPTANCE" and
  failed_stdout["producerSource"]==FAILED_LIBRARY_SOURCE and failed_stdout["manifest"]==failed_manifest,
  "current exact separately admitted lower source and complete manifest pin")
 for name in ("allSourceMetadataNamesXattrsExact","allCacheMetadataNamesXattrsExact","allProvenanceBytesAndMetadataExact","allOutputBytesAndMetadataExact"):
  require(failed_stdout[name] is True,"original lower-admission final flag "+name)
 copy_owner=failed_stdout["rootOwner"]
 require(failed_stdout["root"]=="/var/lib/pinkha-e-failed-native10-plain-copy-20261129-attempt1" and
  type(copy_owner) is list and len(copy_owner)==5 and
  all(type(value) is int and 0<=value<2**63 for value in copy_owner) and
  copy_owner[0]==2049 and copy_owner[1]>0 and copy_owner[2:]==[16832,0,0] and
  failed_stdout["sourceRoot"]=="/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper" and
  failed_stdout["sourceRootOwner"]==[2064,185102,16832,0,0] and
  failed_stdout["sourceCensus"]=={"bytes":1425074,"sha256":"cca349f6349dafa6be46b23eb0d66262976ece94177ae0aeb3ae9119954c6e2a"},
  "qualified distinct ordinary-copy destination; current tree checks stay in Native11")
 require(failed_stdout["policy"]["native10OutcomePreserved"]=="FAIL" and
  failed_stdout["policy"]["newTestEventsCredited"]==0 and
  failed_stdout["policy"]["nativeAcceptance"] is False and
  failed_stdout["policy"]["cacheHitOrBuildFitClaim"] is False and
  failed_stdout["policy"]["readOnlyLowerOnly"] is True and
  failed_stdout["policy"]["ordinaryCopyOnly"] is True and
  failed_stdout["policy"]["destinationEmptyXattrsRequired"] is True and
  failed_stdout["policy"]["sourceXattrsRetainedOnlyAsData"] is True and
  failed_stdout["policy"]["sourceAttributeMutations"]==0,"failed native outcome remains unqualified")
 read_resource(dict(failed_manifest,kind="failed-native10-lower-manifest",owner=ORIGIN_PARENT_OWNER),False)
 observation["failedCacheLower"]=failed_lower
 observation["failedCacheLowerProducerSource"]=FAILED_LIBRARY_SOURCE
 observation["failedCacheLowerCurrentMetadataRecheckedByNativeController"]=False
 observation["preservedNative10Failure"]={"job":"job_ca11912e067d","status":"failed","exitCode":1,
  "originalToolGit":"8aab1ef21d360d9264c0fa6aa3d4545ee7325fdc","originalToolBytes":10934,
  "originalToolSHA256":"5f4b5afd3d85adf85098ceba06e8624a80613f4681a3ee6353255d4dd9c8ff48",
  "failureRetained":True,"newNativeOrTestCredit":False,
  "fullFailureAndCurrentInputMetadataJoinOwnedByNativeController":True}
 del failed_raw,failed_envelope,failed_job,failed_output,failed_stdout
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
 sys.argv=["/mnt/development/projects/evidence/pinkha-e-native97-private-cache-preparation-20261128-attempt1/qualify_native117_native11.py","--root","/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt11","--source-receipt","/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/receipt.json","--source-receipt-sha","e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a","--module-receipt-sha","2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20","--historical-custody-sha","3fc3a93c7bcb799b11618f77af13c5c56d81c7f74a04afc67f208bda02c84f38","--source-completion-sha","7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c"]+["--plain-cache-origin-bytes",str(origin_bytes),"--plain-cache-origin-sha",origin_sha,
  "--failed-cache-lower-receipt-bytes",str(failed_receipt["bytes"]),"--failed-cache-lower-receipt-sha",failed_receipt["sha256"],
  "--failed-cache-lower-manifest-bytes",str(failed_manifest["bytes"]),"--failed-cache-lower-manifest-sha",failed_manifest["sha256"]]
 observation["nativeArgv"]=list(sys.argv)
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
 observation["status"]="PASS_NATIVE11_PRECHECK_NATIVE_RESULT_PENDING"
 print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)
except BaseException as error:
 observation["errors"].append({"type":type(error).__name__,"message":str(error)})
 print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)
 raise SystemExit(1)
# The original runner owns every full-source/custody/resource/child/output check.
# No dispatcher policy is installed into it and no automatic retry is possible.
exec(compile(source,str(path),"exec"),scope,scope)
