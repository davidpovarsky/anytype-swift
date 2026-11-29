import base64,datetime,hashlib,json,os,resource,signal,stat,sys,time
from pathlib import Path
started=time.monotonic()
PACKET_RAW=b""
PACKET_SOURCE=Path("/var/lib/pinkha-w1-structural-native56-20261129-metadata-preparation1/source-packet.json")
PACKET_BYTES=2091019
PACKET_SHA="12bfd264d375e26a1b2a41828c98edc4d0d0346afdeb0b6c21c4602f700644df"
ROOT=Path("/var/lib/pinkha-w1-structural-native56-20261129-metadata1")
ROOT_RESERVE=1073741824
ROOT_INITIAL=1140850688
MEM_INITIAL=2147483648
MEM_RESERVE=1073741824
NAMESPACE_LIMIT=67108864
SOURCE_LIMIT=25165824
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
result={"schema":"pinkha-native56-offline-missing-metadata-observation-v1","status":"PROVISIONAL_NO_ACCEPTANCE","startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourcePacketSHA256":PACKET_SHA,"output":str(ROOT),"commands":[],"errors":[],"statistics":{},"compilationRequested":False,"testExecutionRequested":False,"testMethodsExecuted":0,"nativeInvocations":0,"retainedAccountAccess":False,"eCacheAccess":False,"originalNativeResourceGatesUnchanged":True,"originalInputAuditQualified":False,"stagedInputAuditQualified":False,"controlInputAuditQualified":False,"readonlyModuleViewQualified":False,"externalInputAuditQualified":False,"dependencyDescriptionsQualified":False,"namespaceCreated":False,"terminalReceiptQualified":False}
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
      need(source_files<=897 and source_logical<=10776951 and source_allocated<=SOURCE_LIMIT,"fixed outer ANY897 source payload and allocation cap")
     if p.name=="original.log":need(s.st_size<=LOG_LIMIT,"Go metadata log cap")
    need(allocated<=(NAMESPACE_LIMIT if final else NAMESPACE_LIMIT-FINAL_RESERVE),"metadata allocation/receipt reserve")
  need(allocated<=(NAMESPACE_LIMIT if final else NAMESPACE_LIMIT-FINAL_RESERVE),"metadata namespace allocation cap")
  need(source_allocated<=SOURCE_LIMIT,"outer ANY897 source subtree allocation cap")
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
 need(item.get("schema")=="pinkha-structural-native56-metadata-readonly-views-v1" and item.get("status")=="READY_READONLY_MODULE_VIEW_NOT_GO_EXECUTION" and item.get("stage")=="verified-preexec","verified wrapper receipt")
 expected_argv=[packet["goRoot"]+"/bin/go"]+query["argv"]
 need(item.get("root")==str(ROOT) and item.get("source")==packet["moduleCache"] and item.get("view")==str(ROOT/"module-cache-view") and item.get("cwd")==query["cwd"] and item.get("argv")==expected_argv,"fixed wrapper scope/argv")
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
 sdk_mount=item.get("SDKVerifiedMount",{});sdk_origin=item.get("SDKSourceContainingMountBefore",{})
 need(item.get("SDKSource")==packet["sdkRoot"] and item.get("SDKView")==str(ROOT/"candidate"/".runtime-artifacts"/"sdk-source") and item.get("SDKSourceExpectedIdentity")==packet["sdkOwner"],"exact reused SDK827 source/view role")
 need(item.get("SDKSourceBefore")==item.get("SDKSourceAfter")==item.get("SDKViewAfter") and directory_key(item.get("SDKSourceBefore"))==packet["sdkOwner"],"whole qualified SDK directory metadata/view identity")
 for key in ("SDKViewSTReadonly","SDKSourceMetadataUnchanged","SDKSourceViewIdentityEqual"):need(item.get(key) is True,"positive SDK readonly boundary: "+key)
 need(item.get("SDKNestedSourceOrViewMounts") is False and item.get("SDKSourceCopiedOrModified") is False,"no SDK nested mounts/copy or source mutation")
 need(sdk_mount.get("mountPoint")==str(ROOT/"candidate"/".runtime-artifacts"/"sdk-source") and required.issubset(set(sdk_mount.get("options",[]))) and "rw" not in sdk_mount.get("options",[]),"actual SDK readonly mount options")
 need(sdk_mount.get("majorMinor")==sdk_origin.get("majorMinor") and sdk_mount.get("fileSystemType")==sdk_origin.get("fileSystemType"),"SDK source mount device/type")
 sdk_point=sdk_origin.get("mountPoint");sdk_origin_root=sdk_origin.get("root")
 need(isinstance(sdk_point,str) and isinstance(sdk_origin_root,str) and (packet["sdkRoot"]==sdk_point or packet["sdkRoot"].startswith(sdk_point.rstrip("/")+"/")),"SDK containing mount")
 sdk_relative=packet["sdkRoot"][len(sdk_point.rstrip("/")):].lstrip("/")
 need(sdk_mount.get("root")==sdk_origin_root.rstrip("/")+"/"+sdk_relative and not any(x.startswith(("shared:","master:","propagate_from:")) for x in sdk_mount.get("optionalFields",[])),"exact private qualified SDK bind")
 controls.append(observation)
 result.setdefault("moduleViewReceipts",{})[query["name"]]={**observation,"isolatedNamespace":item["isolatedNamespace"],"originalNamespace":item["originalNamespace"],"sourceViewIdentity":result["moduleCacheBefore"],"verifiedMount":selected,"SDKSourceViewIdentity":packet["sdkOwner"],"SDKVerifiedMount":sdk_mount,"goExecutionClaim":False}
 need(set(result["moduleViewReceipts"]).issubset({"sdk-tests","sdk-space","any-tests"}),"closed per-query module receipts")
 result["readonlyModuleViewQualified"]=set(result["moduleViewReceipts"])=={"sdk-tests","sdk-space","any-tests"}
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

def metadata_index(rows,label,maximum):
 need(0<len(rows)<=maximum,"bounded "+label+" package descriptions")
 index={}
 for row in rows:
  check_time();name=row.get("ImportPath")
  need(isinstance(name,str) and 0<len(name)<=4096 and "\x00" not in name and name not in index,"unique "+label+" import identity")
  need(isinstance(row.get("Name"),str) and row["Name"],"package name")
  index[name]=row
 return index
def dependency_walk(index,starts,label,maximum_edges):
 need(0<len(starts)<=1024,"bounded dependency starting identities")
 queue=list(starts);queued=set(starts);seen=set();edges=0;cgo=[]
 while queue:
  check_time();name=queue.pop()
  if name in seen:continue
  need(len(seen)<1024 and name in index,"bounded resolved dependency identity: "+name);seen.add(name)
  row=index[name]
  if row.get("CgoFiles"):cgo.append(name)
  mapping=row.get("ImportMap",{})
  need(isinstance(mapping,dict) and len(mapping)<=4096 and all(isinstance(k,str) and isinstance(v,str) and len(k)<=4096 and len(v)<=4096 for k,v in mapping.items()),"bounded import map")
  dependencies=metadata_names(row,"Imports")+metadata_names(row,"Deps")
  edges+=len(dependencies);need(edges<=maximum_edges,"bounded "+label+" dependency edges")
  for dependency in dependencies:
   resolved=mapping.get(dependency,dependency)
   if resolved=="C":
    need(bool(row.get("CgoFiles")),"C import only with declared Cgo source");continue
   need(resolved in index,"unresolved "+label+" dependency identity: "+resolved)
   if resolved not in queued:
    need(len(queued)<1024,"dependency worklist admission before append")
    queued.add(resolved);queue.append(resolved)
 return seen,edges,sorted(cgo)
def join_sdk_descriptions(previous,current):
 need(len(previous)==596 and 0<len(current)<=13,"retained596 plus bounded new SDK rows")
 prior=metadata_index(previous,"retained SDK",596);fresh=metadata_index(current,"fresh SDK",13)
 targets={x["importPath"]:x for x in packet["targetPackages"] if x["module"]=="SDK"}
 test_targets={name for name,x in targets.items() if x["testMetadata"]}
 need(set(targets).issubset(fresh),"fresh Object/CRDT and required space production rows")
 sdk_view=str(ROOT/"candidate"/".runtime-artifacts"/"sdk-source")
 for name,row in fresh.items():
  check_time();for_test=row.get("ForTest")
  if name in targets:
   need(not for_test and row.get("Dir")==str(Path(sdk_view)/targets[name]["relative"]),"current SDK production directory")
  elif for_test:
   need(for_test in test_targets and name in (for_test+" ["+for_test+".test]",for_test+"_test ["+for_test+".test]"),"closed SDK test variant")
   need(row.get("Dir")==str(Path(sdk_view)/targets[for_test]["relative"]),"current SDK test directory")
  else:
   need(name.endswith(".test") and name[:-5] in test_targets and row.get("Name")=="main","closed SDK generated test-main identity")
  module=row.get("Module")
  need(isinstance(module,dict) and module.get("Path")=="github.com/anyproto/any-sync-sdk" and module.get("Main") is True and not module.get("Replace") and not module.get("Version"),"SDK command retains its own main module")
  need(module.get("Dir")==sdk_view and module.get("GoMod")==str(Path(sdk_view)/"go.mod"),"SDK command uses exact readonly source view")
 for target in test_targets:
  need(target+" ["+target+".test]" in fresh and target+".test" in fresh,"actual current SDK test and generated-main variants")
 union=dict(prior);union.update(fresh)
 seen,edges,cgo=dependency_walk(union,list(fresh),"SDK",131072)
 changed={str(Path(path).parent) for path in packet["sourceComposition"]["changedSDKSince787"] if path.endswith(".go")}
 current_production=set(packet["retainedMetadata"]["current827ProductionIdentities"])
 old_roots=[root.rstrip("/")+"/" for root in packet["retainedMetadata"]["oldRoots"]]
 retained=[]
 for name in sorted(seen):
  if name in fresh:continue
  row=union[name];directory=row.get("Dir","")
  if isinstance(directory,str):
   for old_root in old_roots:
    if directory.startswith(old_root):
     relative=directory[len(old_root):]
     if relative in changed:
      need(name in current_production and directory==packet["sdkRoot"]+"/"+relative and not row.get("ForTest"),"changed reachable SDK package lacks a current production description: "+name)
  retained.append({"importPath":name,"canonicalDescriptionSHA256":hashlib.sha256((json.dumps(row,sort_keys=True,separators=(",",":"))+"\n").encode("utf-8")).hexdigest()})
 modules={}
 for name in seen:
  m=union[name].get("Module")
  if m:
   need(isinstance(m,dict),"SDK module description")
   modules[(m.get("Path"),m.get("Version"))]=m
 s2=union.get("github.com/klauspost/compress/s2")
 need(s2 is not None and s2.get("Module",{}).get("Path")=="github.com/klauspost/compress" and s2["Module"].get("Version")=="v1.20.3","exact retained SDK S2 identity")
 return {"context":"SDK_MAIN_MODULE","freshPackageRecords":len(fresh),"retainedPackageRecords":596,"reachablePackageCount":len(seen),"dependencyEdges":edges,"reusedDescriptionCount":len(retained),"reusedDescriptions":retained,"freshImportIdentities":sorted(fresh),"reachableModules":list(modules.values()),"packagesWithCgo":cgo,"retainedRawLogs":packet["retainedMetadata"]["logs"],"noUnresolvedDependencyIdentity":True,"externalDependencyBytesQualified":False,"compilerToolClosureQualified":False}
def join_any_descriptions(rows):
 fresh=metadata_index(rows,"fresh ANY dependency graph",1024)
 targets={x["importPath"]:x for x in packet["targetPackages"] if x["module"]=="ANY"}
 need(set(targets).issubset(fresh),"both actual ANY target production records")
 main_root=str(ROOT/"candidate");sdk_view=str(ROOT/"candidate"/".runtime-artifacts"/"sdk-source")
 main_module="github.com/anyproto/any";sdk_module="github.com/anyproto/any-sync-sdk"
 starts=[]
 for name,row in fresh.items():
  check_time();for_test=row.get("ForTest");logical_name=name
  if for_test:
   need(for_test in targets and name.endswith(" ["+for_test+".test]") and name.count(" [")==1,"only variants of the two requested ANY tests")
   logical_name=name.split(" [",1)[0]
   need(logical_name and " " not in logical_name,"closed actual variant base import identity")
   if logical_name==for_test+"_test":logical_name=for_test
  elif name.endswith(".test"):
   need(name[:-5] in targets and row.get("Name")=="main","only requested ANY generated test mains")
   starts.append(name)
  elif name in targets:starts.append(name)
  module=row.get("Module")
  if module is None:
   need(row.get("Standard") is True or row.get("Goroot") is True,"module-less records are actual standard packages")
   directory=row.get("Dir","")
   need(isinstance(directory,str) and (directory==packet["goRoot"]+"/src" or directory.startswith(packet["goRoot"]+"/src/")),"standard package uses exact GOROOT")
   continue
  need(isinstance(module,dict) and isinstance(module.get("Path"),str),"actual complete ANY module record")
  if module["Path"]==main_module:
   need(module.get("Main") is True and not module.get("Replace") and not module.get("Version") and module.get("Dir")==main_root and module.get("GoMod")==main_root+"/go.mod","unchanged original ANY main module")
   if not name.endswith(".test"):
    need(logical_name==main_module or logical_name.startswith(main_module+"/"),"ANY package import scope")
    relative="" if logical_name==main_module else logical_name[len(main_module)+1:]
    need(row.get("Dir")==str(Path(main_root)/relative),"ANY package directory matches original module layout")
  elif module["Path"]==sdk_module:
   replacement=module.get("Replace")
   need(module.get("Main") is not True and module.get("Version")=="v0.8.0" and isinstance(replacement,dict) and replacement.get("Path")=="./.runtime-artifacts/sdk-source" and not replacement.get("Version"),"original ANY local SDK replacement unchanged")
   need(module.get("Dir")==sdk_view and module.get("GoMod")==sdk_view+"/go.mod" and replacement.get("Dir")==sdk_view and replacement.get("GoMod")==sdk_view+"/go.mod","SDK replacement resolves only to qualified readonly827")
   need(logical_name==sdk_module or logical_name.startswith(sdk_module+"/"),"SDK replacement import scope")
   relative="" if logical_name==sdk_module else logical_name[len(sdk_module)+1:]
   need(row.get("Dir")==str(Path(sdk_view)/relative),"actual SDK dependency source directory")
  else:
   need(module.get("Main") is not True,"no other ambient main module")
   replacement=module.get("Replace")
   if replacement:
    need(module["Path"]=="github.com/valyala/fastjson" and replacement.get("Path")=="github.com/rupayon123/fastjson" and replacement.get("Version")=="v1.6.11-0.20260923141322-367520c10fb6","only original ANY fastjson external replacement")
   effective=replacement or module
   directory=row.get("Dir","")
   need(isinstance(effective.get("Version"),str) and effective["Version"] and isinstance(directory,str) and directory.startswith(str(ROOT/"module-cache-view")+"/"),"external ANY source stays in readonly module view")
 for target in targets:
  need(target+" ["+target+".test]" in fresh and target+".test" in fresh,"actual ANY internal test and generated-main variants")
 seen,edges,cgo=dependency_walk(fresh,starts,"ANY",262144)
 need(seen==set(fresh),"complete -deps output is exactly the requested reachable ANY graph")
 modules={}
 for name in sorted(seen):
  m=fresh[name].get("Module")
  if m:modules[(m.get("Path"),m.get("Version"))]=m
 return {"context":"ANY_MAIN_MODULE","freshPackageRecords":len(fresh),"retainedPackageRecords":0,"reachablePackageCount":len(seen),"dependencyEdges":edges,"reusedDescriptionCount":0,"freshImportIdentities":sorted(fresh),"reachableModules":list(modules.values()),"packagesWithCgo":cgo,"noUnresolvedDependencyIdentity":True,"originalModuleRoutingVerified":True,"SDKMetadataNotSubstitutedForANYMVS":True,"externalDependencyBytesQualified":False,"compilerToolClosureQualified":False}
def qualify_target(declared,packages,source_map,root):
 relative=declared["relative"];target_import=declared["importPath"]
 target=[p for p in packages if p.get("ImportPath")==target_import and not p.get("ForTest")]
 need(len(target)==1 and target[0].get("Dir")==str(root/relative),"exact real package target")
 target=target[0]
 declared_go={Path(path).name for path in source_map["files"] if str(Path(path).parent)==relative and path.endswith(".go")}
 selected_categories={name:target.get(name,[]) for name in ("GoFiles","CgoFiles","TestGoFiles","XTestGoFiles","IgnoredGoFiles")}
 all_names=[name for names in selected_categories.values() for name in names]
 need(all(isinstance(name,str) and Path(name).name==name for name in all_names) and len(all_names)==len(set(all_names)) and set(all_names)==declared_go,"complete declared target Go source membership")
 need(not target.get("CgoFiles") and not target.get("InvalidGoFiles"),"no unadmitted target Cgo or invalid source")
 changed=packet["sourceComposition"]["changedSDKSince787"] if declared["module"]=="SDK" else [a["path"] for a in packet["sourceComposition"]["ANYActions"]]
 supplied_here=[path for path in changed if str(Path(path).parent)==relative and path.endswith(".go")]
 need(all(Path(path).name in target.get("TestGoFiles" if path.endswith("_test.go") else "GoFiles",[]) for path in supplied_here),"every current changed target source selected by real metadata")
 return {"moduleContext":declared["module"],"importPath":target_import,"dir":target["Dir"],**selected_categories,"selectedParentsForLaterComponentOnly":declared["selectedParents"],"selectedChildrenForLaterComponentOnly":declared["selectedChildren"],"testExecutionClaim":False,"testMetadataRequested":declared["testMetadata"]}

try:
 phase="initial-input-audit";check_time()
 need(sys.flags.optimize==0,"guards enabled")
 packet_source,PACKET_RAW=file_read(PACKET_SOURCE,PACKET_BYTES,PACKET_SHA,True)
 external.append(packet_source)
 need(hashlib.sha256(PACKET_RAW).hexdigest()==PACKET_SHA,"exact source packet")
 packet=json.loads(PACKET_RAW)
 need(packet["schema"]=="pinkha-native56-offline-missing-target-metadata-inputs-v1" and len(packet["files"])==17 and len(packet["originals"])==1718,"closed native56 metadata packet")
 expected_retained=json.loads("[{\"bytes\":2241722,\"expectedRecords\":594,\"gitBlob\":\"709decad6e0f1bdaf0d395cd1a7dd8b61f152deb\",\"label\":\"retained594\",\"maximumRecords\":594,\"path\":\"/var/lib/pinkha-w1-structural-integrations22-20261128-metadata1/commands/go-list/original.log\",\"sha256\":\"b86bde38f5c70b652f85db633976455c0e9b520276f0973fa91321df971109ba\"},{\"bytes\":164366,\"expectedRecords\":12,\"gitBlob\":\"fd35c2d36617304869930201c77339f9ef16ae52\",\"label\":\"sdk787Tests12\",\"maximumRecords\":12,\"path\":\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/commands/go-list-tests/original.log\",\"sha256\":\"65a6c9e416fd950e7765dbcd2b7d42fd875f4dfcf7d12bcf4c3a1cbaa7c36127\"},{\"bytes\":23894,\"expectedRecords\":2,\"gitBlob\":\"bbcedacb04114d65eabcdaf1279b9793817300df\",\"label\":\"sdk787API2\",\"maximumRecords\":2,\"path\":\"/var/lib/pinkha-w1-structural-replay787-20261129-metadata1/commands/go-list-api/original.log\",\"sha256\":\"a4ef8977075ad78a482f6aad349a5ac1f83984b8e41cc9ce9215018e99601f2d\"},{\"label\":\"sdk827Tests6\",\"maximumRecords\":6,\"expectedRecords\":6,\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/commands/go-list-tests/original.log\",\"gitBlob\":\"bdb4fef54a1be1c1494ccddaccbe504299da2520\",\"bytes\":58121,\"sha256\":\"48064f22d677e50f0155cc1046681956268de043532642a3059f822f073ea477\"},{\"label\":\"sdk827Dependency1\",\"maximumRecords\":1,\"expectedRecords\":1,\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/commands/go-list-dependency/original.log\",\"gitBlob\":\"5b2e0282acbadf50e0f8475a5c2910cd183e4956\",\"bytes\":8405,\"sha256\":\"8684846ffada9b1fe3622bd1d8432ab8cf5cdf6d107b062b3adad985e474c648\"}]")
 need(packet["retainedMetadata"]["logs"]==expected_retained and packet["retainedMetadata"]["packageCount"]==596,"five exact previously qualified SDK metadata logs")
 retained_union={};retained_observations=[]
 for retained_pin in expected_retained:
  check_time()
  observation,retained_raw=file_read(retained_pin["path"],retained_pin["bytes"],retained_pin["sha256"],True)
  external.append(observation);retained_observations.append(observation)
  rows=parse_metadata(retained_raw,retained_pin["label"],retained_pin["maximumRecords"])
  need(len(rows)==retained_pin["expectedRecords"],"exact retained metadata record count")
  names=[row.get("ImportPath") for row in rows]
  need(all(isinstance(name,str) and name for name in names) and len(set(names))==len(names),"unique original log identities")
  for row in rows:retained_union[row["ImportPath"]]=row
 need(len(retained_union)==596,"exact prior596 plus actual827 seven-description replacement union")
 previous_packages=list(retained_union.values());result["retainedMetadataInputs"]=retained_observations
 map_values={}
 for label in ("original","SDK","combined"):
  entry=packet["maps"][label];body=entry["raw"].encode("utf-8")
  need(len(body)==entry["bytes"] and hashlib.sha256(body).hexdigest()==entry["sha256"] and hashlib.sha1(b"blob "+str(len(body)).encode()+b"\0"+body).hexdigest()==entry["gitBlob"],"whole pinned "+label+" source map")
  value=json.loads(body)
  need(set(value)=={"files","modes"} and set(value["files"])==set(value["modes"]),"closed complete source map")
  map_values[label]=value
 original_map=map_values["original"];sdk_map=map_values["SDK"];combined_map=map_values["combined"]
 need(len(original_map["files"])==1638 and len(sdk_map["files"])==827 and len(combined_map["files"])==1724,"fixed source map membership counts")
 need(sum(x["bytes"] for x in sdk_map["files"].values())==7738111 and sum(x["bytes"] for x in combined_map["files"].values())==18515062,"complete current source byte counts")
 sdk_rows=[r for r in packet["originals"] if r["origin"]=="SDK827"]
 any_rows=[r for r in packet["originals"] if r["origin"]=="ANYOriginal"]
 tool_rows=[r for r in packet["originals"] if r["origin"]=="tool"]
 need(len(sdk_rows)==827 and len(any_rows)==888 and len(tool_rows)==3,"exact reused SDK/original ANY/tool source roles")
 sdk_root=Path(packet["sdkRoot"]);any_root=Path(packet["anyOriginalRoot"])
 need(sdk_root==Path("/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/candidate") and sdk_root.resolve(strict=True)==sdk_root and namespace_identity(sdk_root.lstat())==packet["sdkOwner"]==[2049,2898352,16832,0,0],"physical actual qualified827 source owner")
 need(any_root==Path("/mnt/development/projects/evidence/pinkha-w1-fresh-files-open-20261127/attempt7/source") and any_root.resolve(strict=True)==any_root and namespace_identity(any_root.lstat())==packet["anyOriginalOwner"]==[2064,918732,16832,0,0],"physical original outer ANY source owner")
 result["SDKSourceOwner"]=packet["sdkOwner"];result["originalANYSourceOwner"]=packet["anyOriginalOwner"]
 original_any={"files":{k:v for k,v in original_map["files"].items() if not k.startswith(".runtime-artifacts/sdk-source/")},"modes":{k:v for k,v in original_map["modes"].items() if not k.startswith(".runtime-artifacts/sdk-source/")}}
 need(len(original_any["files"])==888 and sum(x["bytes"] for x in original_any["files"].values())==10710945,"complete original outer ANY beforeimage")
 for rows,origin,mapping in ((sdk_rows,sdk_root,sdk_map),(any_rows,any_root,original_any)):
  need(len({r["relativePath"] for r in rows})==len(rows) and {r["relativePath"] for r in rows}==set(mapping["files"]),"complete unique original role paths")
  for r in rows:
   relative=Path(r["relativePath"])
   need(not relative.is_absolute() and all(part not in ("",".","..") for part in relative.parts) and str(origin/relative)==r["path"],"closed declared physical source path")
   need({"bytes":r["bytes"],"sha256":r["sha256"]}==mapping["files"][r["relativePath"]] and r["sourceMode"]==mapping["modes"][r["relativePath"]],"original complete body/map provenance")
   need(r["mode"]==(0o600 if r["origin"]=="SDK827" else r["sourceMode"]) and r["allowAccessTimeChange"] is False,"physical source modes and immutable NOATIME reads")
 audit_pin=packet["sdkHistoricalAudit"]
 need(audit_pin==json.loads("{\"path\":\"/var/lib/pinkha-w1-structural-sdk827-20261129-metadata1/source-inputs-before.json\",\"gitBlob\":\"2ee6025efdf1a3df6a778bc1f78d0ef73f074be3\",\"bytes\":719437,\"sha256\":\"7ad1029ee83eeab85b5a55b1d4894551cd3d1c525713c639b1c81fd66add85a8\"}"),"exact retained current827 original source-audit input")
 audit_observation,audit_raw=file_read(audit_pin["path"],audit_pin["bytes"],audit_pin["sha256"],True)
 external.append(audit_observation);sdk_audit=json.loads(audit_raw)
 sdk_pin={k:v for k,v in packet["maps"]["SDK"].items() if k!="raw"}
 need(sdk_audit["finalSDK827Map"]==sdk_pin and sdk_audit["currentSDK827Map"]==sdk_pin and len(sdk_audit["staged"])==827,"actual historical complete current827 staged map")
 historical_sdk={x["path"]:x for x in sdk_audit["staged"]}
 need(len(historical_sdk)==827 and set(historical_sdk)=={x["path"] for x in sdk_rows},"complete historical current827 path membership")
 for r in sdk_rows:
  old=historical_sdk[r["path"]]
  need(old["bytes"]==r["bytes"] and old["sha256"]==r["sha256"] and len(old["identity"])==10,"whole original current827 body/hash and unrounded ten-field producer record")
 source_contract=packet["sourceContract"];contract_raw=source_contract["raw"].encode("utf-8")
 need(len(contract_raw)==source_contract["bytes"] and hashlib.sha256(contract_raw).hexdigest()==source_contract["sha256"],"exact native56 input/selection contract")
 composition=packet["sourceComposition"]
 need(composition["schema"]=="pinkha-sdk827-readonly-plus-any897-composition-v1" and composition["ANYOriginalFiles"]==888 and composition["ANYCopiedFiles"]==880 and composition["ANYStagedFiles"]==897 and composition["ANYStagedBytes"]==10776951 and composition["SDKFiles"]==827 and composition["SDKBytes"]==7738111 and composition["combinedFiles"]==1724 and composition["combinedBytes"]==18515062 and composition["stageMode"]==0o600 and composition["sourceAllocationLimit"]==SOURCE_LIMIT and composition["sourceDirectoryCount"]==76,"fixed readonly827 plus outer897 composition")
 need(len(composition["ANYActions"])==17,"exact seventeen current outer source bodies")
 payload_by_path={}
 for row in packet["files"]:
  relative=Path(row["path"])
  need(not relative.is_absolute() and relative.parts[0]=="candidate" and len(relative.parts)>2 and all(part not in ("",".","..") for part in relative.parts) and not str(relative).startswith("candidate/.runtime-artifacts/"),"closed outer-only supplied path")
  need(row["path"] not in payload_by_path,"unique supplied source path");payload_by_path[row["path"]]=row
 final_source_map={"files":dict(original_any["files"]),"modes":dict(original_any["modes"])}
 replaced_original_paths=set();supplied_paths=set()
 for action in composition["ANYActions"]:
  check_time();relative=action["path"];before=action["before"];after=action["after"]
  current=final_source_map["files"].get(relative)
  actual_before=None if current is None else {**current,"mode":final_source_map["modes"][relative]}
  need(actual_before==before and action["operation"]==("add" if before is None else "replace"),"exact whole original ANY beforeimage")
  if before is not None:replaced_original_paths.add(relative)
  need(relative not in supplied_paths,"distinct current outer action");supplied_paths.add(relative)
  payload=payload_by_path.get("candidate/"+relative)
  need(payload is not None and payload["bytes"]==after["bytes"] and payload["sha256"]==after["sha256"] and payload["sourceMode"]==after["mode"] and payload["gitBlobSHA"]==after["gitBlob"],"exact current outer payload pin")
  final_source_map["files"][relative]={"bytes":after["bytes"],"sha256":after["sha256"]};final_source_map["modes"][relative]=after["mode"]
 need(len(replaced_original_paths)==8 and len(supplied_paths)==17 and len(final_source_map["files"])==897 and sum(x["bytes"] for x in final_source_map["files"].values())==10776951,"exact eight replacements and nine additions")
 need(set(payload_by_path)=={"candidate/"+x for x in supplied_paths} and set(composition["ANYCopyPaths"])==set(original_any["files"])-replaced_original_paths and len(composition["ANYCopyPaths"])==880,"closed copied/supplied outer membership")
 rebuilt={"files":dict(final_source_map["files"]),"modes":dict(final_source_map["modes"])}
 for relative,value in sdk_map["files"].items():
  key=".runtime-artifacts/sdk-source/"+relative
  need(key not in rebuilt["files"],"SDK view cannot overlap outer source")
  rebuilt["files"][key]=value;rebuilt["modes"][key]=sdk_map["modes"][relative]
 rebuilt_raw=(json.dumps(rebuilt,sort_keys=True,indent=2)+"\n").encode("utf-8")
 need(rebuilt==combined_map and len(rebuilt_raw)==packet["maps"]["combined"]["bytes"] and hashlib.sha256(rebuilt_raw).hexdigest()==packet["maps"]["combined"]["sha256"],"whole coherent1724 composition from actual827 and exact outer delta")
 need(json.loads(contract_raw)["selection"]==packet["selection"] and packet["selection"]["parentCount"]==24 and packet["selection"]["childCount"]==32 and packet["selection"]["eventCount"]==56 and packet["selection"]["oldTestsSelected"]==0,"unchanged native46/inverse10 selections only, no behavior execution")
 need(packet["queryPlan"]==json.loads("[{\"name\":\"sdk-tests\",\"module\":\"SDK\",\"cwd\":\"/var/lib/pinkha-w1-structural-native56-20261129-metadata1/candidate/.runtime-artifacts/sdk-source\",\"test\":true,\"deps\":false,\"targets\":[\"internal/object\",\"internal/crdt\"],\"argv\":[\"list\",\"-test\",\"-json\",\"./internal/object\",\"./internal/crdt\"],\"maximumRecords\":12},{\"name\":\"sdk-space\",\"module\":\"SDK\",\"cwd\":\"/var/lib/pinkha-w1-structural-native56-20261129-metadata1/candidate/.runtime-artifacts/sdk-source\",\"test\":false,\"deps\":false,\"targets\":[\"space\"],\"argv\":[\"list\",\"-json\",\"./space\"],\"maximumRecords\":1},{\"name\":\"any-tests\",\"module\":\"ANY\",\"cwd\":\"/var/lib/pinkha-w1-structural-native56-20261129-metadata1/candidate\",\"test\":true,\"deps\":true,\"targets\":[\"internal/editor\",\"internal/pinkha/migrationnative\"],\"argv\":[\"list\",\"-deps\",\"-test\",\"-json\",\"./internal/editor\",\"./internal/pinkha/migrationnative\"],\"maximumRecords\":1024}]"),"exact three missing-target metadata queries")
 need([(x["module"],x["relative"]) for x in packet["targetPackages"]]==[("SDK","internal/object"),("SDK","internal/crdt"),("SDK","space"),("ANY","internal/editor"),("ANY","internal/pinkha/migrationnative")],"five fixed target/dependency records")
 result["sourceCompositionQualified"]=True
 result["finalSourceMap"]={k:v for k,v in packet["maps"]["combined"].items() if k!="raw"}
 result["reusedSDKMap"]=sdk_pin
 result["selectedParentCount"]=24;result["selectedChildCount"]=32;result["selectedFutureEvents"]=56;result["acceptedReducer15Rerun"]=False
 self_path=Path(__file__);s=self_path.lstat()
 need(s.st_size<=1048576,"controller source size")
 self_observation,self_bytes=file_read(self_path,s.st_size,body=True)
 result["controller"]={k:self_observation[k] for k in ("bytes","sha256")}
 for row in packet["originals"]:
  observation,_=file_read(row["path"],row["bytes"],row["sha256"])
  if "mode" in row:need(stat.S_IMODE(observation["identity"][2])==row["mode"],"exact original role file mode")
  if row["origin"]=="SDK827":need(compare_identity(historical_sdk[row["path"]]["identity"],observation["identity"],True),"historical SDK producer non-atime fields join fresh whole read")
  originals.append((row,observation))
 initial=resources();result["resourcesBefore"]=initial;enforce_floors(initial,True)
 need(ROOT.parent.is_dir() and ROOT.parent.resolve()==ROOT.parent and not ROOT.parent.is_symlink(),"existing physical evidence parent")
 source_fs=os.statvfs(ROOT.parent);source_block=max(source_fs.f_bsize,source_fs.f_frsize,4096)
 need(source_block<=65536,"bounded source allocation granularity")
 source_reserve=sum(((row["bytes"]+source_block-1)//source_block+1)*source_block for row in final_source_map["files"].values())+76*4*source_block
 need(source_reserve<=SOURCE_LIMIT,"outer897 source allocation reservation within24MiB")
 result["sourceAllocationReservation"]={"limit":SOURCE_LIMIT,"reservation":source_reserve,"block":source_block,"logicalBytes":10776951,"files":897,"directories":76,"exclusiveFixedSizeWrites":True}

 module_cache=Path(packet["moduleCache"])
 need(str(module_cache)=="/root/go/pkg/mod" and module_cache.resolve()==module_cache,"fixed physical module root")
 need(namespace_identity(module_cache.lstat())==[2049,529231,16877,0,0],"observed module source identity")
 result["moduleCacheBefore"]=namespace_identity(module_cache.lstat())
 result["parentMountNamespaceBefore"]=mount_namespace()
 phase="owned-staging"
 private_directory(ROOT,True)
 for name in ["candidate","cache","work","commands","module-cache-view"]:private_directory(ROOT/name)
 source_directories={"candidate/.runtime-artifacts","candidate/.runtime-artifacts/sdk-source"}
 for relative in final_source_map["files"]:
  parent=Path("candidate")/Path(relative).parent
  while parent!=Path("candidate"):
   source_directories.add(str(parent));parent=parent.parent
 need(len(source_directories)==75 and len(source_directories)<=512,"exact75 outer/source-view subdirectories plus candidate root")
 for name in sorted(source_directories,key=lambda p:(len(Path(p).parts),p)):private_directory(ROOT/name)
 write_new(ROOT/"controller.py",self_bytes);write_new(ROOT/"source-packet.json",PACKET_RAW)
 original_by_path={row["path"]:before for row,before in originals}
 for row in any_rows:
  if row["relativePath"] in replaced_original_paths:continue
  observation,raw=file_read(row["path"],row["bytes"],row["sha256"],True)
  need(observation==original_by_path[row["path"]],"original source identity unchanged during exact copy")
  staged_row={"path":"candidate/"+row["relativePath"],"bytes":row["bytes"],"sha256":row["sha256"],"sourcePath":row["path"]}
  path=ROOT/staged_row["path"];write_new(path,raw)
  after,_=file_read(path,row["bytes"],row["sha256"]);staged.append((staged_row,after))
 need(len(staged)==880 and sum(row["bytes"] for row,before in staged)==10605748,"exact unchanged outer ANY copy set")
 result["originalANYFilesCopied"]=880
 result["originalANYBytesCopied"]=10605748
 result["SDKFilesCopied"]=0
 result["SDKReusedSourceFiles"]=827
 for row in packet["files"]:
  check_time()
  relative=Path(row["path"]);need(row["path"] in payload_by_path and relative.parts[0]=="candidate" and all(part not in ("",".","..") for part in relative.parts),"closed supplied staged path")
  raw=base64.b64decode(row["base64"],validate=True)
  need(len(raw)==row["bytes"] and hashlib.sha256(raw).hexdigest()==row["sha256"] and hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["gitBlobSHA"],"whole exact supplied payload Git/bytes/SHA identity")
  path=ROOT/relative;write_new(path,raw)
  after,_=file_read(path,row["bytes"],row["sha256"]);staged.append((row,after))
 need(len(staged)==897 and {row["path"] for row,before in staged}=={"candidate/"+path for path in final_source_map["files"]} and sum(row["bytes"] for row,before in staged)==10776951,"complete staged outer ANY source graph")
 result["sourceStageBudget"]=census()
 need(result["sourceStageBudget"]["sourceFiles"]==897 and result["sourceStageBudget"]["sourceLogicalBytes"]==10776951 and result["sourceStageBudget"]["sourceAllocatedBytes"]<=SOURCE_LIMIT,"exact outer source payload and allocated bound before any Go")
 result["SDKViewMountpointIdentity"]=namespace_identity((ROOT/"candidate"/".runtime-artifacts"/"sdk-source").lstat())
 helper=base64.b64decode(packet["ownerHelper"]["base64"],validate=True)
 need(len(helper)==9527 and hashlib.sha256(helper).hexdigest()=="f9de18c0fdc879ff916ba34e9afa0da9d6b91444eebfa1e5a8d6a50d3523ca56","unchanged process owner")
 write_new(ROOT/"owned_commands.py",helper)
 wrapper=base64.b64decode(packet["readonlyWrapper"]["base64"],validate=True)
 need(len(wrapper)==packet["readonlyWrapper"]["bytes"] and hashlib.sha256(wrapper).hexdigest()==packet["readonlyWrapper"]["sha256"],"exact read-only dependency wrapper")
 write_new(ROOT/"module_cache_readonly.py",wrapper)
 for path,raw in [(ROOT/"controller.py",self_bytes),(ROOT/"source-packet.json",PACKET_RAW),(ROOT/"owned_commands.py",helper),(ROOT/"module_cache_readonly.py",wrapper)]:
  observation,_=file_read(path,len(raw),hashlib.sha256(raw).hexdigest())
  controls.append(observation)
 source_audit=save(ROOT/"source-inputs-before.json",{"schema":"pinkha-native56-metadata-exact-source-audit-v1","originals":[{"origin":row["origin"],**before} for row,before in originals],"stagedOuterANY":[before for row,before in staged],"reusedSDK827":[before for row,before in originals if row["origin"]=="SDK827"],"currentSDK827Map":sdk_pin,"originalCombined1638Map":{k:v for k,v in packet["maps"]["original"].items() if k!="raw"},"finalCombined1724Map":result["finalSourceMap"],"SDKHistoricalAudit":audit_observation,"externalReadonlyInputs":external,"sourceContract":{k:v for k,v in source_contract.items() if k!="raw"},"selectedParents":packet["selection"]["parents"],"allOtherTestsUnselected":True,"compilationOrTestAcceptance":False,"identityFieldCount":10,"SDKSourceCopied":False})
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
 packages={"SDK":[],"ANY":[]};raw_log_records=[]
 for query in packet["queryPlan"]:
  check_time()
  if result["commands"]:need(closed_success(result["commands"][-1]),"prior metadata group positively closed")
  argv=["/usr/bin/python3",str(ROOT/"module_cache_readonly.py"),str(ROOT),query["name"]]
  phase="go-metadata-"+query["name"]
  log,row=owner["run"](ROOT/"commands"/("go-list-"+query["name"]),argv,ROOT/"candidate",env,30,observe,save,digest,result["commands"],result["statistics"])
  need(closed_success(row),"normal metadata command closure")
  qualify_module_view(query)
  need(not os.path.ismount(ROOT/"candidate"/".runtime-artifacts"/"sdk-source") and namespace_identity((ROOT/"candidate"/".runtime-artifacts"/"sdk-source").lstat())==result["SDKViewMountpointIdentity"],"SDK bind belongs only to the closed child namespace")
  with os.scandir(ROOT/"candidate"/".runtime-artifacts"/"sdk-source") as entries:need(next(entries,None) is None,"parent SDK view remains its new empty mount point")
  closed_log=logs.get(str(log));need(closed_log is not None and closed_log["sha256"]==row["logSHA256"],"closed bounded log join")
  _,body=file_read(log,closed_log["bytes"],row["logSHA256"],True)
  phase="metadata-decoding-"+query["name"]
  rows=parse_metadata(body,query["name"],query["maximumRecords"])
  need(len(packages[query["module"]])+len(rows)<=(13 if query["module"]=="SDK" else 1024),"separate bounded module-context record counts")
  if query["name"]=="sdk-space":need(len(rows)==1 and rows[0].get("ImportPath")=="github.com/anyproto/any-sync-sdk/space" and not rows[0].get("ForTest"),"one current production space row only")
  packages[query["module"]].extend(rows)
  raw_log_records.append({"query":query["name"],"moduleContext":query["module"],"path":str(log),"bytes":len(body),"sha256":hashlib.sha256(body).hexdigest(),"packageRecords":len(rows)})
 phase="dependency-description-joins"
 sdk_description=join_sdk_descriptions(previous_packages,packages["SDK"])
 any_description=join_any_descriptions(packages["ANY"])
 qualified_targets=[]
 for declared in packet["targetPackages"]:
  check_time()
  is_sdk=declared["module"]=="SDK"
  expected_prefix="github.com/anyproto/any-sync-sdk/" if is_sdk else "github.com/anyproto/any/"
  need(declared["importPath"]==expected_prefix+declared["relative"],"closed real target import path")
  source_map=sdk_map if is_sdk else final_source_map
  target_root=ROOT/"candidate"/".runtime-artifacts"/"sdk-source" if is_sdk else ROOT/"candidate"
  qualified_targets.append(qualify_target(declared,packages[declared["module"]],source_map,target_root))
 result["qualifiedTargets"]=qualified_targets
 summary={"schema":"pinkha-native56-separated-module-metadata-v1","freshPackageRecords":len(packages["SDK"])+len(packages["ANY"]),"recordCountIsPerModuleContext":True,"contexts":{"SDK":sdk_description,"ANY":any_description},"qualifiedTargets":qualified_targets,"rawLogs":raw_log_records,"finalSourceMap":result["finalSourceMap"],"reusedSDKMap":sdk_pin,"descriptionsOnlyNoCompilerOrTestAcceptance":True,"externalDependencyBytesQualified":False,"compilerToolClosureQualified":False,"metadataDoesNotQualifyAnyBehaviorEvents":True}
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
  result["originalInputAuditQualified"]=len(originals)==1718
 except BaseException as e:remember("original-input-final-audit",e)
 try:
  for before in external:
   after,_=file_read(before["path"],before["bytes"],before["sha256"])
   need(after==before,"external packet/retained metadata full identity changed")
  result["externalInputAuditQualified"]=len(external)==7
 except BaseException as e:remember("external-input-final-audit",e)
 try:
  for row,before in staged:
   after,_=file_read(ROOT/row["path"],row["bytes"],row["sha256"])
   need(compare_identity(before["identity"],after["identity"],True),"staged source metadata changed")
  result["stagedInputAuditQualified"]=len(staged)==897
 except BaseException as e:remember("staged-input-final-audit",e)
 try:
  for before in controls:
   after,_=file_read(before["path"],before["bytes"],before["sha256"])
   need(compare_identity(before["identity"],after["identity"],True),"controller/control source changed")
  result["controlInputAuditQualified"]=len(controls)==8
 except BaseException as e:remember("control-input-final-audit",e)
 try:
  check_time()
  if "parentMountNamespaceBefore" in result:
   result["parentMountNamespaceAfter"]=mount_namespace()
   need(result["parentMountNamespaceAfter"]==result["parentMountNamespaceBefore"],"parent mount namespace changed")
   need(namespace_identity(Path(packet["moduleCache"]).lstat())==result["moduleCacheBefore"],"module source root identity changed")
  if root_identity is not None:
   need(namespace_identity(ROOT.lstat())==root_identity,"owned root identity final")
   need(not os.path.ismount(ROOT/"module-cache-view") and not os.path.ismount(ROOT/"candidate"/".runtime-artifacts"/"sdk-source"),"child source/module mount leaked into parent")
   need(namespace_identity(Path(packet["sdkRoot"]).lstat())==packet["sdkOwner"] and namespace_identity(Path(packet["anyOriginalRoot"]).lstat())==packet["anyOriginalOwner"],"same original input roots after queries")
   need(namespace_identity((ROOT/"candidate"/".runtime-artifacts"/"sdk-source").lstat())==result["SDKViewMountpointIdentity"],"same empty SDK mountpoint owner")
   with os.scandir(ROOT/"candidate"/".runtime-artifacts"/"sdk-source") as entries:need(next(entries,None) is None,"no SDK copy or write in parent view")
   result["resourcesAfter"]=resources();enforce_floors(result["resourcesAfter"])
   result["namespaceBeforeReceipts"]=census()
  else:need(False,"owned namespace was not fully established")
 except BaseException as e:remember("final-scope-and-resources",e)
 result["endedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat();result["seconds"]=time.monotonic()-started
 result["computedOutcome"]="PASS_GO_DEPENDENCY_METADATA_ONLY" if not result["errors"] and result["originalInputAuditQualified"] and result["stagedInputAuditQualified"] and result["controlInputAuditQualified"] and result["readonlyModuleViewQualified"] and result["externalInputAuditQualified"] and result["dependencyDescriptionsQualified"] and len(result["commands"])==3 and all(closed_success(row) for row in result["commands"]) else "FAIL_GO_DEPENDENCY_METADATA"
 try:
  check_time();need(root_identity is not None,"no retained owned namespace")
  primary=save_final(ROOT/"result.json",result)
  sync_directory(ROOT)
  primary_observation,_=file_read(primary["path"],primary["bytes"],primary["sha256"])
  after_primary=census(True);enforce_floors(resources())
  candidate={"schema":"pinkha-go-metadata-terminal-candidate-v1","status":"QUALIFICATION_CANDIDATE_NO_STANDALONE_ACCEPTANCE","computedOutcome":result["computedOutcome"],"terminalReceiptQualified":False,"requiresExactSuccessfulControllerStdout":True,"primary":primary_observation,"namespaceAfterPrimary":after_primary,"controller":result.get("controller"),"sourcePacketSHA256":PACKET_SHA,"commandsNormallyClosed":len(result["commands"])==3 and all(closed_success(row) for row in result["commands"]),"testsExecuted":0}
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
 check_time()
if output["status"]!="PASS_GO_DEPENDENCY_METADATA_ONLY":raise SystemExit(1)
