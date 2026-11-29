import base64,datetime,hashlib,json,os,resource,signal,stat,sys,time
from pathlib import Path
started=time.monotonic()
PACKET_RAW=b""
PACKET_SOURCE=Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata-preparation1/source-packet.json")
PACKET_BYTES=1199797
PACKET_SHA="96df5d46af15f9d9147f5a6e4d80def942ac8a841a72e127c5005a17f09d7e1d"
ROOT=Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1")
ROOT_RESERVE=1073741824
ROOT_INITIAL=1140850688
MEM_INITIAL=2147483648
MEM_RESERVE=1073741824
NAMESPACE_LIMIT=67108864
SOURCE_LIMIT=16777216
FINAL_RESERVE=524288
LOG_LIMIT=8388608
RSS_LIMIT=536870912
MAIN_SECONDS=90
FINAL_SECONDS=30
ABSOLUTE_SECONDS=150
deadline=started+MAIN_SECONDS
sys.dont_write_bytecode=True
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(16777216,16777216))
resource.setrlimit(resource.RLIMIT_CPU,(60,60))
resource.setrlimit(resource.RLIMIT_AS,(268435456,4294967296))
os.umask(0o077)
result={"schema":"pinkha-sdk827-offline-metadata-refresh-observation-v1","status":"PROVISIONAL_NO_ACCEPTANCE","startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourcePacketSHA256":PACKET_SHA,"output":str(ROOT),"commands":[],"errors":[],"statistics":{},"compilationRequested":False,"testExecutionRequested":False,"testMethodsExecuted":0,"nativeInvocations":0,"retainedAccountAccess":False,"eCacheAccess":False,"originalNativeResourceGatesUnchanged":True,"originalInputAuditQualified":False,"stagedInputAuditQualified":False,"controlInputAuditQualified":False,"readonlyModuleViewQualified":False,"externalInputAuditQualified":False,"dependencyDescriptionsQualified":False,"namespaceCreated":False,"terminalReceiptQualified":False}
root_identity=None
staged=[]
controls=[]
originals=[]
external=[]
logs={}
owner={}
phase="initialization"
def need(value,message):
 if not value: raise RuntimeError(message)
def check_time():
 need(time.monotonic()<deadline,"bounded "+phase+" deadline")
def interrupted(number,_frame):
 raise RuntimeError("metadata controller interrupted by signal "+str(number))
for number in (signal.SIGTERM,signal.SIGINT):
 signal.signal(number,interrupted)
signal.pthread_sigmask(signal.SIG_UNBLOCK,{signal.SIGTERM,signal.SIGINT})
def identity(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def namespace_identity(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def file_read(path,size,sha=None,body=False):
 check_time();path=Path(path)
 need(path.is_absolute() and path.resolve(strict=True)==path,"physical canonical input path")
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  before=os.fstat(fd)
  need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==size,"bounded regular input: "+str(path))
  h=hashlib.sha256();n=0;parts=[]
  while n<=size:
   check_time()
   chunk=os.read(fd,min(1048576,size+1-n))
   if not chunk:break
   n+=len(chunk);need(n<=size,"read bound");h.update(chunk)
   if body:parts.append(chunk)
  need(n==size and (sha is None or h.hexdigest()==sha),"whole bytes differ: "+str(path))
  need(identity(before)==identity(os.fstat(fd))==identity(path.lstat()),"input changed while read: "+str(path))
  return {"path":str(path),"bytes":size,"sha256":h.hexdigest(),"identity":identity(before)},b"".join(parts) if body else None
 finally:os.close(fd)
def sync_directory(path):
 check_time()
 fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
 try:os.fsync(fd);check_time()
 finally:os.close(fd)
def private_directory(path,root=False):
 global root_identity
 check_time();path=Path(path)
 need(not os.path.lexists(path),"new directory already exists: "+str(path))
 previous=signal.pthread_sigmask(signal.SIG_BLOCK,{signal.SIGTERM,signal.SIGINT})
 fd=None
 try:
  os.mkdir(path,0o700)
  if root:
   result["namespaceCreated"]=True
   root_identity=namespace_identity(path.lstat())
   result["namespaceCreatedIdentity"]=root_identity
  fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_CLOEXEC)
  now=os.fstat(fd)
  need(stat.S_ISDIR(now.st_mode) and now.st_uid==os.geteuid(),"new directory owner")
  if root:need(root_identity==namespace_identity(now),"new root identity")
  os.fchmod(fd,0o700)
  if root:
   root_identity=namespace_identity(os.fstat(fd))
   result["namespaceOwnedIdentity"]=root_identity
  os.fsync(fd)
  need(path.resolve()==path and stat.S_IMODE(os.fstat(fd).st_mode)==0o700,"physical private directory")
  sync_directory(path.parent)
 finally:
  if fd is not None:os.close(fd)
  signal.pthread_sigmask(signal.SIG_SETMASK,previous)
 check_time()
def write_new(path,raw):
 check_time();path=Path(path)
 need(path.is_relative_to(ROOT) and len(raw)<=16777216,"bounded owned output path")
 need(root_identity==namespace_identity(ROOT.lstat()),"owned output root")
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW|os.O_CLOEXEC,0o600)
 try:
  view=memoryview(raw)
  while view:
   check_time();n=os.write(fd,view);need(n>0,"write progress");view=view[n:]
  os.fsync(fd);check_time()
 finally:os.close(fd)
def save(path,value):
 check_time()
 raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode("utf-8")
 write_new(path,raw)
 return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
final_receipt_charged=0
final_receipt_sizes={"result.json":393216,"terminal-candidate.json":32768,"terminal-failure.json":32768}
def save_final(path,value):
 global final_receipt_charged
 check_time();path=Path(path)
 need(path.parent==ROOT and path.name in final_receipt_sizes,"fixed final receipt")
 raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode("utf-8")
 need(len(raw)<=final_receipt_sizes[path.name],"encoded final receipt cap")
 fs=os.statvfs(ROOT);block=max(fs.f_bsize,fs.f_frsize,4096)
 need(block<=65536,"bounded receipt allocation granularity")
 def rounded(size):return ((size+block-1)//block)*block
 pending=[]
 if path.name=="result.json":pending=["terminal-candidate.json","terminal-failure.json"]
 elif path.name=="terminal-candidate.json":pending=["terminal-failure.json"]
 charged=rounded(len(raw))
 needed=final_receipt_charged+charged+sum(rounded(final_receipt_sizes[name]) for name in pending)
 need(needed<=FINAL_RESERVE-65536,"combined primary/terminal/fallback allocation reserve")
 # Charge before writing: partial exclusive outputs also consume this budget.
 final_receipt_charged+=charged
 write_new(path,raw)
 return {"path":str(path),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"allocationChargedBytes":charged,"cumulativeFinalReceiptCharge":final_receipt_charged,"reservedDirectoryAndMetadataBytes":65536}
def digest(path):
 check_time();path=Path(path);s=path.lstat()
 need(s.st_size<=LOG_LIMIT,"command log size bound")
 item,_=file_read(path,s.st_size)
 logs[str(path)]=item
 return item["sha256"]
def resources():
 check_time()
 with open("/proc/meminfo","r") as f:raw=f.read(65537)
 need(len(raw)<=65536,"bounded memory metadata")
 mem=int(next(x.split()[1] for x in raw.splitlines() if x.startswith("MemAvailable:")))*1024
 def free(path):
  s=os.statvfs(path);return s.f_bavail*s.f_frsize
 return {"rootFreeBytes":free("/"),"developmentFreeBytes":free("/mnt/development"),"MemAvailableBytes":mem}
def enforce_floors(r,initial=False):
 need(r["rootFreeBytes"]>=(ROOT_INITIAL if initial else ROOT_RESERVE),"ROOT metadata reserve plus bounded new output")
 # This separate metadata component writes only its fresh ROOT namespace.
 # DEV is observed but never charged; all original native/Files gates remain unchanged.
 need(r["MemAvailableBytes"]>=(MEM_INITIAL if initial else MEM_RESERVE),"memory reserve")
def census(final=False):
 check_time();need(root_identity==namespace_identity(ROOT.lstat()),"owned namespace identity changed")
 count=1;allocated=0;source_allocated=0;source_files=0;source_logical=0;began=time.monotonic();stack=[(ROOT,0)]
 while stack:
  check_time();need(time.monotonic()-began<3,"bounded output census")
  directory,depth=stack.pop()
  need(depth<=12,"output depth cap")
  try:s=directory.lstat()
  except FileNotFoundError:
   if directory==ROOT:raise
   continue
  need(stat.S_ISDIR(s.st_mode) and s.st_dev==root_identity[0],"physical output directory")
  allocated+=s.st_blocks*512
  if directory.is_relative_to(ROOT/"candidate"):source_allocated+=s.st_blocks*512
  try:entries=os.scandir(directory)
  except FileNotFoundError:
   if directory==ROOT:raise
   continue
  with entries:
   for entry in entries:
    check_time();need(time.monotonic()-began<3,"bounded output census enumeration")
    count+=1;need(count<=4096,"output entry cap")
    p=Path(entry.path)
    try:s=entry.stat(follow_symlinks=False)
    except FileNotFoundError:continue
    if stat.S_ISDIR(s.st_mode):
     need(depth+1<=12 and s.st_dev==root_identity[0],"output directory bound")
     stack.append((p,depth+1))
    else:
     need(stat.S_ISREG(s.st_mode) and s.st_nlink==1 and s.st_dev==root_identity[0],"nonregular or linked output")
     allocated+=s.st_blocks*512
     if p.is_relative_to(ROOT/"candidate"):
      source_allocated+=s.st_blocks*512;source_files+=1;source_logical+=s.st_size
      need(source_files<=827 and source_logical<=7738111 and source_allocated<=SOURCE_LIMIT,"fixed SDK827 source payload and allocation cap")
     if p.name=="original.log":need(s.st_size<=LOG_LIMIT,"Go metadata log cap")
    need(allocated<=(NAMESPACE_LIMIT if final else NAMESPACE_LIMIT-FINAL_RESERVE),"metadata allocation/receipt reserve")
  need(allocated<=(NAMESPACE_LIMIT if final else NAMESPACE_LIMIT-FINAL_RESERVE),"metadata namespace allocation cap")
  need(source_allocated<=SOURCE_LIMIT,"SDK827 source subtree allocation cap")
 result["statistics"]["maximumAllocatedBytes"]=max(result["statistics"].get("maximumAllocatedBytes",0),allocated)
 result["statistics"]["maximumEntries"]=max(result["statistics"].get("maximumEntries",0),count)
 result["statistics"]["maximumSourceAllocatedBytes"]=max(result["statistics"].get("maximumSourceAllocatedBytes",0),source_allocated)
 return {"allocatedBytes":allocated,"entries":count,"sourceAllocatedBytes":source_allocated,"sourceFiles":source_files,"sourceLogicalBytes":source_logical,"includesFinalReceipts":final}
def group_rss():
 check_time()
 if not result["commands"]:return 0
 row=result["commands"][-1];pid=row.get("pid")
 if pid is None or row.get("processGroupAbsent"):return 0
 os.waitid(os.P_PID,pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
 need(os.getpgid(pid)==pid and os.getsid(pid)==pid,"owned metadata leader identity")
 total=0
 for member in [pid]+owner["other_group_members"](pid):
  check_time()
  try:
   with open(Path("/proc")/str(member)/"stat","rb") as stream:raw=stream.read(8193)
   need(len(raw)<=8192,"bounded process identity")
   fields=raw[raw.rfind(b') ')+2:].split()
   need(len(fields)>=22 and int(fields[2])==pid and int(fields[3])==pid,"owned metadata member identity")
   total+=int(fields[21])*os.sysconf("SC_PAGE_SIZE")
  except (FileNotFoundError,ProcessLookupError):continue
 result["statistics"]["maximumSampledGroupRSSBytes"]=max(result["statistics"].get("maximumSampledGroupRSSBytes",0),total)
 return total
def observe():
 try:
  check_time();r=resources();enforce_floors(r);census()
  need(group_rss()<=RSS_LIMIT,"metadata group RSS cap")
  return None
 except BaseException as e:return type(e).__name__+": "+str(e)
def mount_namespace():
 check_time()
 fd=os.open("/proc/self/ns/mnt",os.O_RDONLY|os.O_CLOEXEC)
 try:
  value=os.fstat(fd)
  return {"device":value.st_dev,"inode":value.st_ino}
 finally:os.close(fd)
def qualify_module_view(query):
 check_time()
 path=ROOT/("module-cache-view-"+query["name"]+"-receipt.json");metadata=path.lstat()
 need(metadata.st_size<=16384 and stat.S_IMODE(metadata.st_mode)==0o600 and metadata.st_uid==os.geteuid(),"bounded private mount receipt")
 observation,raw=file_read(path,metadata.st_size,body=True)
 item=json.loads(raw)
 need(item.get("schema")=="pinkha-structural-sdk827-metadata-readonly-module-view-v1" and item.get("status")=="READY_READONLY_MODULE_VIEW_NOT_GO_EXECUTION" and item.get("stage")=="verified-preexec","verified wrapper receipt")
 expected_argv=[packet["goRoot"]+"/bin/go"]+query["argv"]
 need(item.get("root")==str(ROOT) and item.get("source")==packet["moduleCache"] and item.get("view")==str(ROOT/"module-cache-view") and item.get("cwd")==str(ROOT/"candidate") and item.get("argv")==expected_argv,"fixed wrapper scope/argv")
 own=item.get("wrapperSource",{})
 need(own.get("path")==str(ROOT/"module_cache_readonly.py") and own.get("bytes")==packet["readonlyWrapper"]["bytes"] and own.get("sha256")==packet["readonlyWrapper"]["sha256"],"exact wrapper source receipt")
 def directory_key(value):
  need(isinstance(value,dict),"directory metadata object")
  return [value.get(k) for k in ("device","inode","mode","uid","gid")]
 need(item.get("sourceExpectedIdentity")==result["moduleCacheBefore"],"fixed source receipt identity")
 need(item.get("sourceBefore")==item.get("sourceAfter") and directory_key(item.get("sourceBefore"))==result["moduleCacheBefore"] and directory_key(item.get("viewAfter"))==result["moduleCacheBefore"],"whole source metadata/view identity")
 need(directory_key(item.get("rootBefore"))==root_identity and directory_key(item.get("candidateBefore"))==result["candidateIdentity"],"wrapper owned root/candidate join")
 need(item.get("originalNamespace")==result["parentMountNamespaceBefore"] and item.get("isolatedNamespace")!=item.get("originalNamespace"),"child namespace changed from actual parent")
 for key in ("viewSTReadonly","sourceViewIdentityEqual","sourceMetadataUnchanged","namespaceChangedBeforeMount","propagationMadePrivateRecursively","noChildBeforeExec","noCleanupOrDeletion"):
  need(item.get(key) is True,"wrapper positive boundary: "+key)
 for key in ("nestedSourceOrViewMounts","goExecutionClaim","parentNamespaceUnchangedClaim"):
  need(item.get(key) is False,"wrapper narrow claim: "+key)
 required={"ro","nosuid","nodev","noexec","noatime"}
 need(set(item.get("requiredMountOptions",[]))==required and item.get("bindFlags")==4096 and item.get("readonlyRemountFlags")==5167,"exact wrapper mount policy")
 selected=item.get("verifiedMount",{});source=item.get("sourceContainingMountBefore",{})
 need(selected.get("mountPoint")==str(ROOT/"module-cache-view") and required.issubset(set(selected.get("options",[]))) and "rw" not in selected.get("options",[]),"actual read-only mount options")
 need(selected.get("majorMinor")==source.get("majorMinor") and selected.get("fileSystemType")==source.get("fileSystemType"),"source mount device/type")
 point=source.get("mountPoint");source_root=source.get("root")
 need(isinstance(point,str) and isinstance(source_root,str) and (packet["moduleCache"]==point or packet["moduleCache"].startswith(point.rstrip("/")+"/")),"source containing mount")
 relative=packet["moduleCache"][len(point.rstrip("/")):].lstrip("/")
 expected_root=source_root.rstrip("/")+"/"+relative
 need(selected.get("root")==expected_root and not any(x.startswith(("shared:","master:","propagate_from:")) for x in selected.get("optionalFields",[])),"exact private source bind")
 need(item.get("wrapperDeadlineSeconds")==10.0 and item.get("receiptMaximumBytes")==16384 and 0<=item.get("wrapperElapsedSecondsBeforeReceipt",11)<10,"bounded wrapper receipt")
 controls.append(observation)
 result.setdefault("moduleViewReceipts",{})[query["name"]]={**observation,"isolatedNamespace":item["isolatedNamespace"],"originalNamespace":item["originalNamespace"],"sourceViewIdentity":result["moduleCacheBefore"],"verifiedMount":selected,"goExecutionClaim":False}
 need(set(result["moduleViewReceipts"]).issubset({"tests","dependency"}),"closed per-query module receipts")
 result["readonlyModuleViewQualified"]=set(result["moduleViewReceipts"])=={"tests","dependency"}
def compare_identity(before,after,allow_access_time):
 x=list(before);y=list(after)
 if allow_access_time:x[7]=y[7]
 return x==y
def remember(label,e):
 result["errors"].append({"phase":label,"type":type(e).__name__,"message":str(e)})
def closed_success(row):
 return row.get("exitCode")==0 and row.get("processGroupAbsent") is True and row.get("forcedCleanup") is False and not row.get("signals") and not row.get("cleanupErrors") and not row.get("stopReason") and not row.get("originalError") and not row.get("retentionError")

def parse_metadata(raw,label,maximum):
 check_time();need(isinstance(raw,bytes) and len(raw)<=LOG_LIMIT,"bounded "+label+" metadata bytes")
 value=raw.decode("utf-8");decoder=json.JSONDecoder();position=0;rows=[]
 while position<len(value):
  check_time()
  while position<len(value) and value[position].isspace():position+=1
  if position==len(value):break
  row,position=decoder.raw_decode(value,position)
  need(isinstance(row,dict) and len(rows)<maximum,"bounded "+label+" metadata objects")
  need(not row.get("Error") and not row.get("DepsErrors") and not row.get("Incomplete"),label+" metadata errors")
  rows.append(row)
 need(rows,label+" metadata empty")
 return rows

def metadata_names(row,key):
 values=row.get(key,[])
 need(isinstance(values,list) and len(values)<=4096,"bounded metadata list "+key)
 need(all(isinstance(x,str) and 0<len(x)<=4096 and "\x00" not in x for x in values),"metadata string list "+key)
 return values

def join_dependency_descriptions(previous,current):
 need(len(previous)==596 and 0<len(current)<=16,"fixed retained596 and bounded fresh current package counts")
 prior={};fresh={}
 for rows,index,label in ((previous,prior,"retained"),(current,fresh,"fresh")):
  for row in rows:
   check_time();name=row.get("ImportPath")
   need(isinstance(name,str) and 0<len(name)<=4096 and "\x00" not in name and name not in index,"unique "+label+" import identity")
   need(isinstance(row.get("Name"),str) and row["Name"],"package name")
   index[name]=row
 targets={x["importPath"]:x for x in packet["targetPackages"]}
 test_targets={name for name,x in targets.items() if x["testMetadata"]}
 need(set(targets).issubset(fresh),"all three current reachable SDK packages refreshed")
 for name,row in fresh.items():
  check_time();for_test=row.get("ForTest")
  if name in targets:
   need(not for_test and row.get("Dir")==str(ROOT/"candidate"/targets[name]["relative"]),"fresh production package directory")
  elif for_test:
   need(for_test in test_targets and name in (for_test+" ["+for_test+".test]",for_test+"_test ["+for_test+".test]"),"closed test variant identity")
   need(row.get("Dir")==str(ROOT/"candidate"/targets[for_test]["relative"]),"test variant source directory")
  else:
   need(name.endswith(".test") and name[:-5] in test_targets and row.get("Name")=="main","closed generated test-main identity")
  module=row.get("Module")
  need(isinstance(module,dict) and module.get("Path")=="github.com/anyproto/any-sync-sdk" and module.get("Main") is True and not module.get("Replace") and not module.get("Version"),"unchanged main-module identity")
  need(module.get("Dir")==str(ROOT/"candidate") and module.get("GoMod")==str(ROOT/"candidate"/"go.mod"),"fresh main-module location")
 union=dict(prior);union.update(fresh)
 changed={str(Path(path).parent) for path in packet["sourceComposition"]["changedSince787"] if path.endswith(".go")}
 old_sdk_roots=[root.rstrip("/")+"/" for root in packet["retainedMetadata"]["oldRoots"]]
 queue=list(fresh);queued=set(fresh);seen=set();edges=0;retained=[];cgo=[]
 while queue:
  check_time();name=queue.pop()
  if name in seen:continue
  need(len(seen)<1024,"dependency-description node cap");seen.add(name)
  need(name in union,"unresolved dependency identity: "+name)
  row=union[name]
  if name not in fresh:
   directory=row.get("Dir","")
   if isinstance(directory,str):
    for old_sdk in old_sdk_roots:
     if directory.startswith(old_sdk):
      relative=directory[len(old_sdk):]
      need(relative not in changed,"changed SDK dependency was not refreshed: "+relative)
   retained.append({"importPath":name,"canonicalDescriptionSHA256":hashlib.sha256((json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")).hexdigest()})
  if row.get("CgoFiles"):cgo.append(name)
  mapping=row.get("ImportMap",{})
  need(isinstance(mapping,dict) and len(mapping)<=4096 and all(isinstance(k,str) and isinstance(v,str) and len(k)<=4096 and len(v)<=4096 for k,v in mapping.items()),"bounded import map")
  dependencies=metadata_names(row,"Imports")+metadata_names(row,"Deps")
  edges+=len(dependencies);need(edges<=131072,"dependency-description edge cap")
  for dependency in dependencies:
   resolved=mapping.get(dependency,dependency)
   if resolved=="C":
    need(bool(row.get("CgoFiles")),"C import only with declared Cgo source")
    continue
   need(resolved in union,"unresolved dependency identity: "+resolved)
   if resolved not in queued:
    need(len(queued)<1024,"dependency worklist admission before append")
    queued.add(resolved);queue.append(resolved)
 modules={}
 for name in seen:
  m=union[name].get("Module")
  if m:
   need(isinstance(m,dict),"module description")
   key=(m.get("Path"),m.get("Version"))
   modules[key]=m
 s2=union.get("github.com/klauspost/compress/s2")
 need(s2 is not None and s2.get("Module",{}).get("Path")=="github.com/klauspost/compress" and s2["Module"].get("Version")=="v1.20.3","retained exact S2 description")
 return {"schema":"pinkha-sdk827-reused-dependency-descriptions-v1","freshPackageRecords":len(fresh),"retainedPackageRecords":596,
  "reachablePackageCount":len(seen),"reusedDescriptionCount":len(retained),"reusedDescriptions":sorted(retained,key=lambda x:x["importPath"]),
  "freshImportIdentities":sorted(fresh),"reachableModules":list(modules.values()),"packagesWithCgo":sorted(cgo),
  "retainedRawLogs":packet["retainedMetadata"]["logs"],"noUnresolvedDependencyIdentity":True,
  "externalDependencyBytesQualified":False,"compilerToolClosureQualified":False,
  "descriptionsOnlyNoCompilerOrTestAcceptance":True,"optionalStoreServicePackagesQualified":False}

try:
 phase="initial-input-audit";check_time()
 need(sys.flags.optimize==0,"guards enabled")
 packet_source,PACKET_RAW=file_read(PACKET_SOURCE,PACKET_BYTES,PACKET_SHA,True)
 external.append(packet_source)
 need(hashlib.sha256(PACKET_RAW).hexdigest()==PACKET_SHA,"exact source packet")
 packet=json.loads(PACKET_RAW)
 need(packet["schema"]=="pinkha-sdk827-offline-current-metadata-inputs-v1" and len(packet["files"])==42 and len(packet["originals"])==790,"closed SDK827 metadata packet")
 expected_retained=json.loads("[{\"label\":\"retained594\",\"maximumRecords\":594,\"expectedRecords\":594,\"path\":\"/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/commands/go-list/original.log\",\"gitBlob\":\"709decad6e0f1bdaf0d395cd1a7dd8b61f152deb\",\"bytes\":2241722,\"sha256\":\"b86bde38f5c70b652f85db633976455c0e9b520276f0973fa91321df971109ba\"},{\"label\":\"sdk787Tests12\",\"maximumRecords\":12,\"expectedRecords\":12,\"path\":\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/commands/go-list-tests/original.log\",\"gitBlob\":\"fd35c2d36617304869930201c77339f9ef16ae52\",\"bytes\":164366,\"sha256\":\"65a6c9e416fd950e7765dbcd2b7d42fd875f4dfcf7d12bcf4c3a1cbaa7c36127\"},{\"label\":\"sdk787API2\",\"maximumRecords\":2,\"expectedRecords\":2,\"path\":\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/commands/go-list-api/original.log\",\"gitBlob\":\"bbcedacb04114d65eabcdaf1279b9793817300df\",\"bytes\":23894,\"sha256\":\"a4ef8977075ad78a482f6aad349a5ac1f83984b8e41cc9ce9215018e99601f2d\"}]")
 need(packet["retainedMetadata"]["logs"]==expected_retained and packet["retainedMetadata"]["packageCount"]==596,"three exact previously qualified metadata logs")
 retained_union={};retained_observations=[]
 for retained_pin in expected_retained:
  check_time()
  observation,retained_raw=file_read(retained_pin["path"],retained_pin["bytes"],retained_pin["sha256"],True)
  external.append(observation);retained_observations.append(observation)
  rows=parse_metadata(retained_raw,retained_pin["label"],retained_pin["maximumRecords"])
  need(len(rows)==retained_pin["expectedRecords"],"exact retained metadata record count")
  names=[row.get("ImportPath") for row in rows]
  need(all(isinstance(name,str) and name for name in names) and len(set(names))==len(names),"unique identities within each original metadata log")
  for row in rows:retained_union[row["ImportPath"]]=row
 need(len(retained_union)==596,"exact594 plus12 plus2 description replacement union")
 previous_packages=list(retained_union.values())
 result["retainedMetadataInputs"]=retained_observations
 sdk_rows=[r for r in packet["originals"] if "relativePath" in r]
 need(len(sdk_rows)==787 and sum(r["bytes"] for r in sdk_rows)==7223830,"complete787 previously staged SDK slice")
 need(len({r["relativePath"] for r in sdk_rows})==787,"unique original SDK paths")
 sdk_root=Path(packet["sdkRoot"])
 need(sdk_root.is_absolute() and sdk_root.resolve(strict=True)==sdk_root and namespace_identity(sdk_root.lstat())==packet["sourceOwner"]==[2049,2894345,16832,0,0],"physical original SDK787 root and actual owner")
 for r in sdk_rows:
  relative=Path(r["relativePath"])
  need(not relative.is_absolute() and all(p not in ("",".","..") for p in relative.parts) and str(sdk_root/relative)==r["path"],"closed original SDK source path")
  need(r["mode"]==0o600 and r["sourceMode"] in (0o600,0o644),"uniform private staged mode separately from logical source provenance")
 source_contract=packet["sourceContract"];contract_raw=source_contract["raw"].encode("utf-8")
 need(len(contract_raw)==source_contract["bytes"] and hashlib.sha256(contract_raw).hexdigest()==source_contract["sha256"],"exact SDK827 metadata source contract")
 composition=packet["sourceComposition"]
 need(composition["schema"]=="pinkha-sdk787-to827-direct-exact-composition-v1" and composition["originalFiles"]==787 and composition["copiedOriginalFiles"]==785 and composition["suppliedFiles"]==42 and composition["stagedFiles"]==827 and composition["stagedBytes"]==7738111 and composition["stageMode"]==0o600 and composition["sourceAllocationLimit"]==SOURCE_LIMIT and composition["sourceDirectoryCount"]==57,"fixed SDK827 composition")
 need(len(composition["actions"])==42 and len(composition["changedSince787"])==42 and composition["changedSince787"]==[row["path"] for row in composition["actions"]],"finite exact current source action set")
 payload_by_path={}
 for row in packet["files"]:
  relative=Path(row["path"])
  need(not relative.is_absolute() and len(relative.parts)>=3 and relative.parts[0]=="candidate" and all(part not in ("",".","..") for part in relative.parts),"safe supplied source path")
  need(row["path"] not in payload_by_path,"unique supplied source path")
  payload_by_path[row["path"]]=row
 final_source_map={"files":{row["relativePath"]:{"bytes":row["bytes"],"sha256":row["sha256"]} for row in sdk_rows},"modes":{row["relativePath"]:row["sourceMode"] for row in sdk_rows}}
 original_map_raw=(json.dumps(final_source_map,sort_keys=True,indent=2)+"\n").encode("utf-8")
 need(len(original_map_raw)==composition["prior787Map"]["bytes"] and hashlib.sha256(original_map_raw).hexdigest()==composition["prior787Map"]["sha256"],"whole original787 source provenance map before actions")
 replaced_original_paths=set();supplied_paths=set()
 for action in composition["actions"]:
  check_time();relative=action["path"];before=action["before"];after=action["after"]
  current=final_source_map["files"].get(relative)
  actual_before=None if current is None else {**current,"mode":final_source_map["modes"][relative]}
  need(actual_before==before and action["operation"]==("add" if before is None else "replace"),"whole declared original beforeimage")
  if before is not None:replaced_original_paths.add(relative)
  need(relative not in supplied_paths,"distinct declared source action");supplied_paths.add(relative)
  payload=payload_by_path.get("candidate/"+relative)
  need(payload is not None and payload["bytes"]==after["bytes"] and payload["sha256"]==after["sha256"] and payload["sourceMode"]==after["mode"] and payload["gitBlobSHA"]==after["gitBlob"],"final source body exact declared payload")
  final_source_map["files"][relative]={"bytes":after["bytes"],"sha256":after["sha256"]}
  final_source_map["modes"][relative]=after["mode"]
 final_source_map_raw=(json.dumps(final_source_map,sort_keys=True,indent=2)+"\n").encode("utf-8")
 need(len(replaced_original_paths)==2 and len(supplied_paths)==42 and set(payload_by_path)=={"candidate/"+path for path in supplied_paths},"closed replacements and supplied path set")
 need(len(final_source_map["files"])==827 and sum(row["bytes"] for row in final_source_map["files"].values())==7738111 and len(final_source_map_raw)==composition["finalMap"]["bytes"] and hashlib.sha256(final_source_map_raw).hexdigest()==composition["finalMap"]["sha256"],"whole final SDK827 source map")
 need(json.loads(contract_raw)["selection"]==packet["selection"] and packet["selection"]["parentCount"]==14 and packet["selection"]["childCount"]==60 and packet["selection"]["oldTestsSelected"]==0,"current future causal6 and journal68 selection only, no test execution")
 need(packet["queryPlan"]==json.loads("[{\"name\":\"tests\",\"targets\":[\"internal/structural\",\"internal/migrationintent\"],\"test\":true,\"argv\":[\"list\",\"-test\",\"-json\",\"./internal/structural\",\"./internal/migrationintent\"]},{\"name\":\"dependency\",\"targets\":[\"internal/crdt\"],\"test\":false,\"argv\":[\"list\",\"-json\",\"./internal/crdt\"]}]"),"exact two current-only no-deps metadata queries")
 need([row["relative"] for row in packet["targetPackages"]]==["internal/structural","internal/migrationintent","internal/crdt"],"three exact current component packages")
 result["sourceCompositionQualified"]=True
 result["finalSourceMap"]={**composition["finalMap"],"files":827,"bytesOfSources":7738111}
 result["selectedParentCount"]=14;result["selectedChildCount"]=60;result["acceptedReducer15Rerun"]=False
 self_path=Path(__file__);s=self_path.lstat()
 need(s.st_size<=1048576,"controller source size")
 self_observation,self_bytes=file_read(self_path,s.st_size,body=True)
 result["controller"]={k:self_observation[k] for k in ("bytes","sha256")}
 for row in packet["originals"]:
  observation,_=file_read(row["path"],row["bytes"],row["sha256"])
  if "mode" in row:need(stat.S_IMODE(observation["identity"][2])==row["mode"],"original SDK file mode")
  originals.append((row,observation))
 initial=resources();result["resourcesBefore"]=initial;enforce_floors(initial,True)
 need(ROOT.parent.is_dir() and ROOT.parent.resolve()==ROOT.parent and not ROOT.parent.is_symlink(),"existing physical evidence parent")
 source_fs=os.statvfs(ROOT.parent);source_block=max(source_fs.f_bsize,source_fs.f_frsize,4096)
 need(source_block<=65536,"bounded source allocation granularity")
 source_reserve=sum(((row["bytes"]+source_block-1)//source_block+1)*source_block for row in final_source_map["files"].values())+57*4*source_block
 need(source_reserve<=SOURCE_LIMIT,"fixed827 source allocation reservation within16MiB")
 result["sourceAllocationReservation"]={"limit":SOURCE_LIMIT,"reservation":source_reserve,"block":source_block,"logicalBytes":7738111,"files":827,"directories":57,"exclusiveFixedSizeWrites":True}

 module_cache=Path(packet["moduleCache"])
 need(str(module_cache)=="/root/go/pkg/mod" and module_cache.resolve()==module_cache,"fixed physical module root")
 need(namespace_identity(module_cache.lstat())==[2049,529231,16877,0,0],"observed module source identity")
 result["moduleCacheBefore"]=namespace_identity(module_cache.lstat())
 result["parentMountNamespaceBefore"]=mount_namespace()
 phase="owned-staging"
 private_directory(ROOT,True)
 for name in ["candidate","cache","work","commands","module-cache-view"]:private_directory(ROOT/name)
 source_directories={"candidate/internal","candidate/internal/structural"}
 for relative in final_source_map["files"]:
  parent=Path("candidate")/Path(relative).parent
  while parent!=Path("candidate"):
   source_directories.add(str(parent));parent=parent.parent
 need(len(source_directories)==56 and len(source_directories)<=512,"exact56 SDK subdirectories plus candidate root")
 for name in sorted(source_directories,key=lambda p:(len(Path(p).parts),p)):private_directory(ROOT/name)
 write_new(ROOT/"controller.py",self_bytes);write_new(ROOT/"source-packet.json",PACKET_RAW)
 original_by_path={row["path"]:before for row,before in originals}
 for row in sdk_rows:
  if row["relativePath"] in replaced_original_paths:continue
  observation,raw=file_read(row["path"],row["bytes"],row["sha256"],True)
  need(observation==original_by_path[row["path"]],"original source identity unchanged during exact copy")
  staged_row={"path":"candidate/"+row["relativePath"],"bytes":row["bytes"],"sha256":row["sha256"],"sourcePath":row["path"]}
  path=ROOT/staged_row["path"];write_new(path,raw)
  after,_=file_read(path,row["bytes"],row["sha256"]);staged.append((staged_row,after))
 need(len(staged)==785 and sum(row["bytes"] for row,before in staged)==7152676,"exact unchanged SDK787 copy set")
 result["originalSDKFilesCopied"]=785
 result["originalSDKBytesCopied"]=7152676
 for row in packet["files"]:
  check_time()
  relative=Path(row["path"]);need(row["path"] in payload_by_path and relative.parts[0]=="candidate" and all(part not in ("",".","..") for part in relative.parts),"closed supplied staged path")
  raw=base64.b64decode(row["base64"],validate=True)
  need(len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"],"staged payload identity")
  path=ROOT/relative;write_new(path,raw)
  after,_=file_read(path,row["bytes"],row["sha256"]);staged.append((row,after))
 need(len(staged)==827 and {row["path"] for row,before in staged}=={"candidate/"+path for path in final_source_map["files"]} and sum(row["bytes"] for row,before in staged)==7738111,"complete staged source graph")
 result["sourceStageBudget"]=census()
 need(result["sourceStageBudget"]["sourceFiles"]==827 and result["sourceStageBudget"]["sourceLogicalBytes"]==7738111 and result["sourceStageBudget"]["sourceAllocatedBytes"]<=SOURCE_LIMIT,"exact complete source payload and allocated bound before any Go")
 helper=base64.b64decode(packet["ownerHelper"]["base64"],validate=True)
 need(len(helper)==9527 and hashlib.sha256(helper).hexdigest()=="f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56","unchanged process owner")
 write_new(ROOT/"owned_commands.py",helper)
 wrapper=base64.b64decode(packet["readonlyWrapper"]["base64"],validate=True)
 need(len(wrapper)==packet["readonlyWrapper"]["bytes"] and hashlib.sha256(wrapper).hexdigest()==packet["readonlyWrapper"]["sha256"],"exact read-only dependency wrapper")
 write_new(ROOT/"module_cache_readonly.py",wrapper)
 for path,raw in [(ROOT/"controller.py",self_bytes),(ROOT/"source-packet.json",PACKET_RAW),(ROOT/"owned_commands.py",helper),(ROOT/"module_cache_readonly.py",wrapper)]:
  observation,_=file_read(path,len(raw),hashlib.sha256(raw).hexdigest())
  controls.append(observation)
 source_audit=save(ROOT/"source-inputs-before.json",{"schema":"pinkha-sdk827-metadata-exact-source-audit-v1","originals":[before for row,before in originals],"staged":[before for row,before in staged],"currentSDK827Map":packet["sourceMap"],"priorSDK787Map":composition["prior787Map"],"finalSDK827Map":composition["finalMap"],"externalReadonlyInputs":external,"correctedContract":{k:v for k,v in packet["sourceContract"].items() if k!="raw"},"selectedParents":packet["selection"]["parents"],"allOtherSDKTestsUnselected":True,"compilationOrTestAcceptance":False})
 observation,_=file_read(source_audit["path"],source_audit["bytes"],source_audit["sha256"])
 controls.append(observation);result["sourceInputBefore"]=observation
 exec(compile(helper,"owned_commands.py","exec"),owner)
 child_original=owner["child_signals"]
 def child_setup():
  child_original()
  resource.setrlimit(resource.RLIMIT_CPU,(30,30));resource.setrlimit(resource.RLIMIT_FSIZE,(8388608,8388608));resource.setrlimit(resource.RLIMIT_AS,(4294967296,4294967296));resource.setrlimit(resource.RLIMIT_NOFILE,(256,256));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 owner["child_signals"]=child_setup
 owner["install_interrupt_handlers"]()
 go_root=packet["goRoot"]
 need(go_root=="/mnt/development/toolchains/go1.27.4/go","fixed Go root")
 env={"PATH":go_root+"/bin:/usr/bin:/bin","GOROOT":go_root,"GOMODCACHE":str(ROOT/"module-cache-view"),"GOCACHE":str(ROOT/"cache"),"GOTMPDIR":str(ROOT/"work"),"TMPDIR":str(ROOT/"work"),"GOENV":"off","GOWORK":"off","GOTOOLCHAIN":"local","GOPROXY":"off","GOSUMDB":"off","GOFLAGS":"-mod=readonly","GOMAXPROCS":"2","GOMEMLIMIT":"256MiB","CGO_ENABLED":"1","GOOS":"linux","GOARCH":"arm64","CC":"/usr/bin/aarch64-linux-gnu-gcc-13","CXX":"/usr/bin/aarch64-linux-gnu-g++-13","LANG":"C.UTF-8","LC_ALL":"C.UTF-8","TZ":"UTC","PYTHONDONTWRITEBYTECODE":"1"}
 result["environment"]=env
 result["candidateIdentity"]=namespace_identity((ROOT/"candidate").lstat())
 packages=[];raw_log_records=[]
 for query in packet["queryPlan"]:
  check_time()
  if result["commands"]:need(closed_success(result["commands"][-1]),"prior metadata group positively closed")
  argv=["/usr/bin/python3",str(ROOT/"module_cache_readonly.py"),str(ROOT),query["name"]]
  phase="go-metadata-"+query["name"]
  log,row=owner["run"](ROOT/"commands"/("go-list-"+query["name"]),argv,ROOT/"candidate",env,45,observe,save,digest,result["commands"],result["statistics"])
  need(closed_success(row),"normal metadata command closure")
  qualify_module_view(query)
  closed_log=logs.get(str(log));need(closed_log is not None and closed_log["sha256"]==row["logSHA256"],"closed bounded log join")
  _,raw=file_read(log,closed_log["bytes"],row["logSHA256"],True)
  phase="metadata-decoding-"+query["name"]
  rows=parse_metadata(raw,query["name"],16)
  need(len(packages)+len(rows)<=16,"combined fresh metadata object bound")
  packages.extend(rows)
  raw_log_records.append({"query":query["name"],"path":str(log),"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"packageRecords":len(rows)})
 phase="dependency-description-join"
 description_join=join_dependency_descriptions(previous_packages,packages)
 qualified_targets=[]
 for declared in packet["targetPackages"]:
  check_time();relative=declared["relative"];target_import=declared["importPath"]
  need(target_import=="github.com/anyproto/any-sync-sdk/"+relative,"actual module import path")
  target=[p for p in packages if p.get("ImportPath")==target_import and not p.get("ForTest")]
  need(len(target)==1 and target[0].get("Dir")==str(ROOT/"candidate"/relative),"exact real package target")
  target=target[0]
  declared_go={Path(path).name for path in final_source_map["files"] if str(Path(path).parent)==relative and path.endswith(".go")}
  selected_categories={name:target.get(name,[]) for name in ("GoFiles","TestGoFiles","XTestGoFiles","IgnoredGoFiles")}
  all_names=[name for names in selected_categories.values() for name in names]
  need(all(isinstance(name,str) and Path(name).name==name for name in all_names) and len(all_names)==len(set(all_names)) and set(all_names)==declared_go,"complete declared Go source membership")
  need(not target.get("CgoFiles") and not target.get("InvalidGoFiles"),"no unadmitted target Cgo or invalid source")
  supplied_here=[action["path"] for action in composition["actions"] if str(Path(action["path"]).parent)==relative]
  need(all(Path(path).name in target.get("TestGoFiles" if path.endswith("_test.go") else "GoFiles",[]) for path in supplied_here),"every supplied whole target body selected by actual Go metadata")
  qualified_targets.append({"importPath":target_import,"dir":target["Dir"],**selected_categories,"selectedParentsForLaterComponentOnly":declared["selectedParents"],"selectedChildrenForLaterComponentOnly":declared["selectedChildren"],"testExecutionClaim":False,"testMetadataRequested":declared["testMetadata"]})
 result["qualifiedTargets"]=qualified_targets
 summary={**description_join,"qualifiedTargets":qualified_targets,"rawLogs":raw_log_records,"finalSourceMap":result["finalSourceMap"]}
 save(ROOT/"dependency-summary.json",summary);result["dependencySummary"]=summary
 result["dependencyDescriptionsQualified"]=True
except BaseException as e:
 remember(phase,e)
finally:
 phase="bounded-finalization";deadline=min(started+ABSOLUTE_SECONDS,time.monotonic()+FINAL_SECONDS)
 terminal_qualified=False;primary=None;terminal=None;fallback=None
 try:
  for row,before in originals:
   after,_=file_read(row["path"],row["bytes"],row["sha256"])
   need(compare_identity(before["identity"],after["identity"],row["allowAccessTimeChange"]),"original input metadata changed")
  result["originalInputAuditQualified"]=len(originals)==790
 except BaseException as e:remember("original-input-final-audit",e)
 try:
  for before in external:
   after,_=file_read(before["path"],before["bytes"],before["sha256"])
   need(after==before,"external packet/retained metadata full identity changed")
  result["externalInputAuditQualified"]=len(external)==4
 except BaseException as e:remember("external-input-final-audit",e)
 try:
  for row,before in staged:
   after,_=file_read(ROOT/row["path"],row["bytes"],row["sha256"])
   need(compare_identity(before["identity"],after["identity"],True),"staged source metadata changed")
  result["stagedInputAuditQualified"]=len(staged)==827
 except BaseException as e:remember("staged-input-final-audit",e)
 try:
  for before in controls:
   after,_=file_read(before["path"],before["bytes"],before["sha256"])
   need(compare_identity(before["identity"],after["identity"],True),"controller/control source changed")
  result["controlInputAuditQualified"]=len(controls)==7
 except BaseException as e:remember("control-input-final-audit",e)
 try:
  check_time()
  if "parentMountNamespaceBefore" in result:
   result["parentMountNamespaceAfter"]=mount_namespace()
   need(result["parentMountNamespaceAfter"]==result["parentMountNamespaceBefore"],"parent mount namespace changed")
   need(namespace_identity(Path(packet["moduleCache"]).lstat())==result["moduleCacheBefore"],"module source root identity changed")
  if root_identity is not None:
   need(namespace_identity(ROOT.lstat())==root_identity,"owned root identity final")
   need(not os.path.ismount(ROOT/"module-cache-view"),"child mount leaked into parent")
   result["resourcesAfter"]=resources();enforce_floors(result["resourcesAfter"])
   result["namespaceBeforeReceipts"]=census()
  else:need(False,"owned namespace was not fully established")
 except BaseException as e:remember("final-scope-and-resources",e)
 result["endedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat();result["seconds"]=time.monotonic()-started
 result["computedOutcome"]="PASS_GO_DEPENDENCY_METADATA_ONLY" if not result["errors"] and result["originalInputAuditQualified"] and result["stagedInputAuditQualified"] and result["controlInputAuditQualified"] and result["readonlyModuleViewQualified"] and result["externalInputAuditQualified"] and result["dependencyDescriptionsQualified"] and len(result["commands"])==2 and all(closed_success(row) for row in result["commands"]) else "FAIL_GO_DEPENDENCY_METADATA"
 try:
  check_time();need(root_identity is not None,"no retained owned namespace")
  primary=save_final(ROOT/"result.json",result)
  sync_directory(ROOT)
  primary_observation,_=file_read(primary["path"],primary["bytes"],primary["sha256"])
  after_primary=census(True);enforce_floors(resources())
  candidate={"schema":"pinkha-go-metadata-terminal-candidate-v1","status":"QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE","computedOutcome":result["computedOutcome"],"terminalReceiptQualified":False,"requiresExactSuccessfulControllerStdout":True,"primary":primary_observation,"namespaceAfterPrimary":after_primary,"controller":result.get("controller"),"sourcePacketSHA256":PACKET_SHA,"commandsNormallyClosed":len(result["commands"])==2 and all(closed_success(row) for row in result["commands"]),"testsExecuted":0}
  terminal=save_final(ROOT/"terminal-candidate.json",candidate)
  sync_directory(ROOT)
  terminal_observation,_=file_read(terminal["path"],terminal["bytes"],terminal["sha256"])
  final_namespace=census(True);final_resources=resources();enforce_floors(final_resources);check_time()
  terminal_qualified=True
 except BaseException as e:
  remember("final-retention",e);result["computedOutcome"]="FAIL_GO_DEPENDENCY_METADATA"
  try:
   check_time()
   if root_identity is not None:
    fallback=save_final(ROOT/"terminal-failure.json",{"status":"FAIL_GO_DEPENDENCY_METADATA","terminalReceiptQualified":False,"primary":primary,"terminalCandidate":terminal,"errors":result["errors"],"seconds":time.monotonic()-started})
    sync_directory(ROOT)
    file_read(fallback["path"],fallback["bytes"],fallback["sha256"])
  except BaseException as final_error:remember("bounded-failure-retention",final_error)
 output={"status":result["computedOutcome"] if terminal_qualified else "FAIL_GO_DEPENDENCY_METADATA","terminalReceiptQualified":terminal_qualified,"output":str(ROOT),"controller":result.get("controller"),"sourcePacketSHA256":PACKET_SHA,"namespaceCreated":result["namespaceCreated"],"primary":primary,"terminalCandidate":terminal,"failureFallback":fallback,"commands":result["commands"],"errors":result["errors"],"originalInputAuditQualified":result["originalInputAuditQualified"],"stagedInputAuditQualified":result["stagedInputAuditQualified"],"controlInputAuditQualified":result["controlInputAuditQualified"],"readonlyModuleViewQualified":result["readonlyModuleViewQualified"],"moduleViewReceipts":result.get("moduleViewReceipts"),"externalInputAuditQualified":result["externalInputAuditQualified"],"dependencyDescriptionsQualified":result["dependencyDescriptionsQualified"],"statistics":result["statistics"],"dependencyPackageCount":result.get("dependencySummary",{}).get("freshPackageRecords"),"rawLogs":result.get("dependencySummary",{}).get("rawLogs"),"seconds":time.monotonic()-started,"testMethodsExecuted":0}
 if terminal_qualified:output.update(namespaceAfterFinalReceipts=final_namespace,resourcesAfterFinalReceipts=final_resources)
 print(json.dumps(output,sort_keys=True),flush=True)
if output["status"]!="PASS_GO_DEPENDENCY_METADATA_ONLY":raise SystemExit(1)
