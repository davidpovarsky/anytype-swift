def cold_checked_file(path,limit=8*1024**2):
 st=path.lstat()
 assert stat.S_ISREG(st.st_mode) and not path.is_symlink() and st.st_size<=limit,str(path)
 raw=path.read_bytes()
 assert len(raw)==st.st_size
 after=path.lstat()
 assert (after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns)==(st.st_dev,st.st_ino,st.st_size,st.st_mtime_ns)
 return raw

def cold_private_directory(path):
 st=path.lstat()
 assert stat.S_ISDIR(st.st_mode) and not path.is_symlink() and path.resolve()==path,str(path)
 assert st.st_uid==os.geteuid() and st.st_mode&0o500==0o500 and not st.st_mode&0o7022,str(path)
 return {"path":str(path),"mode":stat.S_IMODE(st.st_mode),"uid":st.st_uid,"gid":st.st_gid,"device":st.st_dev,"inode":st.st_ino}

def cold_source_snapshot():
 rows={}
 for p in sorted(buildBase.rglob("*")):
  rel=p.relative_to(buildBase)
  if ".swiftpm" in rel.parts or ".build" in rel.parts:continue
  st=p.lstat()
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode) and not p.is_symlink(),str(p)
  raw=cold_checked_file(p)
  rows["Modules/PinkhaKit/"+str(rel)]={"size":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
   "gitBlob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),"mode":stat.S_IMODE(st.st_mode)}
 return rows

def cold_materialize_original_package():
 global coldOwnerRaw,coldSourceRows
 assert not os.path.lexists(buildBase) and not os.path.lexists(evidence/"private-cache")
 owner={"schema":"pinkha-heading-original-cold-owner/1","agent_id":"agent-30674a23edc04dc3b3771c6d255c64dd",
  "conversation_id":"conv-255b921ab603498188a57fe1ea49dfdb","source":source,
  "phase":str(evidence),"grantSHA256":COLD_GRANT_SHA256,"cacheReuse":False,
  "originalSourceReadOnly":str(root),"coldBuildAllocationBytes":COLD_DISK,"coldMemoryBytes":COLD_MEMORY}
 coldOwnerRaw=(json.dumps(owner,sort_keys=True,indent=2)+"\n").encode()
 with coldOwnerPath.open("xb") as f:f.write(coldOwnerRaw)
 buildBase.mkdir(parents=True,mode=0o700)
 package_rows={name:value for name,value in before.items() if name.startswith("Modules/PinkhaKit/")}
 assert len(package_rows)==298 and len(before)==301
 for name,value in sorted(package_rows.items()):
  original=root/name;raw=cold_checked_file(original)
  assert len(raw)==value["size"] and hashlib.sha256(raw).hexdigest()==value["sha256"]
  target=buildBase/pathlib.PurePosixPath(name).relative_to("Modules/PinkhaKit")
  target.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
  with target.open("xb") as f:f.write(raw)
  original_mode=stat.S_IMODE(original.lstat().st_mode)
  assert not original_mode&0o7000 and original_mode&0o400
  target.chmod(original_mode)
  assert stat.S_IMODE(target.lstat().st_mode)==original_mode
 for name in ["scratch","downloads","configuration","security","clang-modules","swift-modules","tmp"]:
  (evidence/"private-cache"/name).mkdir(parents=True,mode=0o700)
 coldSourceRows=cold_source_snapshot()
 assert set(coldSourceRows)==set(package_rows)
 assert {n:{"size":v["size"],"sha256":v["sha256"]} for n,v in coldSourceRows.items()}==package_rows
 receipt["coldOriginalPackage"]={"originalInputs":298,"AppGrammarOriginalInputs":3,"contracts":13,
  "copy":str(buildBase),"allOriginalBytesAndModesPreserved":True,"manifest":coldSourceRows,
  "noGeneratedHarnessOrManifestAdaptation":True}
 (evidence/"cold-original-package-before.json").write_text(json.dumps(coldSourceRows,sort_keys=True,indent=2))
 return owner

def cold_initialize_resource_reader():
 header=headerRoot/"usr/include/sys/resource.h"
 raw=cold_checked_file(header,1024*1024);text=raw.decode()
 body=re.search(r"struct\s+rusage_info_v0\s*\{([^}]+)\}",text,re.S)
 assert body and re.search(r"#define\s+RUSAGE_INFO_V0\s+0\b",text)
 actual=re.findall(r"(uint8_t|uint64_t)\s+(\w+)(?:\[(\d+)\])?\s*;",body.group(1))
 expected=[("uint8_t","ri_uuid","16")]+[("uint64_t",n,"") for n,_ in COLD_RUSAGE_FIELDS]
 assert actual==expected and ctypes.sizeof(ColdRusageV0)==96
 assert hasattr(libproc,"proc_pid_rusage")
 libproc.proc_pid_rusage.argtypes=[ctypes.c_int,ctypes.c_int,ctypes.c_void_p]
 libproc.proc_pid_rusage.restype=ctypes.c_int
 receipt["coldMemoryReader"]={"api":"proc_pid_rusage/RUSAGE_INFO_V0","structBytes":96,
  "installedHeader":str(header),"installedHeaderSHA256":hashlib.sha256(raw).hexdigest(),
  "fields":[n for n,_ in ColdRusageV0._fields_],"sameUIDCurrentGroupNumericObservationOnly":True,
  "primaryHeaderGitBlob":"dc1871bc8d8380c76581642f0de7997d8b9e3487"}

def cold_allocated_snapshot(activeChild=None):
 active=activeChild is not None and activeChild.returncode is None and any(p is activeChild for _,p in ownedChildren) and id(activeChild) not in retiredChildren
 active_label=next((name for name,p in ownedChildren if p is activeChild),None)
 allocated=0;logical=0;count=0;seen=set();stack=[evidence];misses=[]
 cold_private_directory(evidence)
 assert cold_checked_file(coldOwnerPath,65536)==coldOwnerRaw
 started=time.monotonic()
 mutable=evidence/"private-cache"
 protected=[cache/"checkouts",cache/"repositories",downloads,evidence/"private-cache/configuration",evidence/"private-cache/security"]
 while stack:
  p=stack.pop()
  assert time.monotonic()-started<8 and count<=100000,"bounded own budget enumeration"
  # Source files, owner/phase roots, and closed Git/dependency state are never
  # volatile. During resolve only, its new private scratch/downloads can change.
  allowed_missing=(active and p!=mutable and mutable in p.parents and
   (active_label=="Original full PinkhaKit cold resolve" or
    (active_label=="Original full PinkhaKit Core10" or str(active_label).startswith("App syntax parse: ")) and
    not any(p==q or q in p.parents for q in protected)))
  try:st=p.lstat()
  except FileNotFoundError:
   if allowed_missing:
    assert len(misses)<256,"bounded active compiler temporary observations"
    misses.append(str(p));continue
   raise
  count+=1;key=(st.st_dev,st.st_ino)
  if key not in seen:
   seen.add(key);allocated+=st.st_blocks*512
   if stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode):logical+=st.st_size
  if stat.S_ISDIR(st.st_mode):
   try:
    with os.scandir(p) as it:
     for x in it:
      stack.append(pathlib.Path(x.path))
      assert count+len(stack)<=100000,"bounded own enumeration queue"
   except FileNotFoundError:
    if allowed_missing:
     assert len(misses)<256
     misses.append(str(p));continue
    raise
  else:assert stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode),str(p)
 return {"allocatedBytes":allocated,"logicalBytes":logical,"nodes":count,
  "transientMissing":misses,"activeMutableObservation":active,
  "actualOwnedLabel":active_label,"strictImmutableInventoryClaim":False,
  "elapsedSeconds":time.monotonic()-started}

def cold_budget(label,child=None,force=False):
 global coldLastDisk,coldLastDiskAt
 now=time.monotonic()
 assert now-COLD_STARTED<COLD_PHASE_SECONDS,"cold overall deadline"
 assert cold_checked_file(coldOwnerPath,65536)==coldOwnerRaw
 if force or coldLastDisk is None or now-coldLastDiskAt>=1.0:
  coldLastDisk=cold_allocated_snapshot(child);coldLastDiskAt=time.monotonic()
  coldMetrics["transientMissingObservations"]+=len(coldLastDisk["transientMissing"])
  coldMetrics["maxAllocatedBytes"]=max(coldMetrics["maxAllocatedBytes"],coldLastDisk["allocatedBytes"])
  coldMetrics["maxLogicalBytes"]=max(coldMetrics["maxLogicalBytes"],coldLastDisk["logicalBytes"])
 self_rss=int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
 groups=[];resident=0
 for label0,p in ownedChildren:
  if p.returncode is not None:continue
  group=direct_pids(2,p.pid,allow_empty=True);values=[]
  for pid in group["pids"]:
   usage=ColdRusageV0();ctypes.set_errno(0)
   code=libproc.proc_pid_rusage(pid,0,ctypes.byref(usage));err=ctypes.get_errno()
   if code and err==3:
    values.append({"pid":pid,"state":"vanished-during-current-numeric-observation"});continue
   assert code==0,{"rusagePID":pid,"return":code,"errno":err}
   resident+=int(usage.ri_resident_size)
   values.append({"pid":pid,"residentBytes":int(usage.ri_resident_size),
    "physicalFootprintBytes":int(usage.ri_phys_footprint),"numericObservationOnly":True})
  groups.append({"label":label0,"pgid":p.pid,"values":values})
 total_rss=self_rss+resident
 coldMetrics["maxRSSBytes"]=max(coldMetrics["maxRSSBytes"],total_rss)
 free=shutil.disk_usage("/System/Volumes/Data").free
 required_free=max(0,requiredBytes-min(coldLastDisk["allocatedBytes"],COLD_DISK))
 disk_limit=COLD_BUILD_DISK_STOP if child is not None and child.returncode is None else COLD_DISK
 sample={"at":datetime.datetime.now(datetime.timezone.utc).isoformat(),"label":label,
  "elapsedSeconds":time.monotonic()-COLD_STARTED,"selfHighWaterRSS":self_rss,
  "activeOwnedGroupRSS":resident,"sumRSS":total_rss,"groupObservations":groups,
  "currentAllocatedObservation":coldLastDisk,"freeBytes":free,"requiredFreeBytes":required_free,
  "diskStopBytes":disk_limit,"allocationBytes":COLD_DISK,"memoryBytes":COLD_MEMORY}
 last=coldMetrics["lastSampleMonotonic"]
 if last is not None:coldMetrics["maxBudgetIntervalSeconds"]=max(coldMetrics["maxBudgetIntervalSeconds"],now-last)
 coldMetrics["lastSampleMonotonic"]=now;coldMetrics["samples"]+=1
 receipt["coldResourceHighWater"]=dict(coldMetrics)
 with (evidence/"cold-budget-observations.jsonl").open("a") as f:f.write(json.dumps(sample,sort_keys=True)+"\n")
 assert coldLastDisk["allocatedBytes"]<=disk_limit and coldLastDisk["logicalBytes"]<=disk_limit,"cold disk observation ceiling"
 assert total_rss<=COLD_MEMORY,"cold owned process memory ceiling"
 assert free>=required_free,"original OS/peer/remaining-cold-growth floor"
 return sample

def cold_wait_owned(child,label,seconds):
 end=min(time.monotonic()+seconds,COLD_STARTED+COLD_PHASE_SECONDS)
 while True:
  old=signal.pthread_sigmask(signal.SIG_BLOCK,COLD_SIGNALS)
  try:
   if child.returncode is not None:return child.returncode
   pid,status,usage=os.wait4(child.pid,os.WNOHANG)
   assert pid in (0,child.pid)
   if pid:
    child.returncode=os.waitstatus_to_exitcode(status)
    coldTerminalUsage[str(child.pid)]={"label":label,"pid":child.pid,"pgid":child.pid,
     "waitStatus":status,"exitCode":child.returncode,"childMaxRSSBytes":int(usage.ru_maxrss),
     "parentReaped":True,"futureSignalAuthority":False}
    receipt["coldTerminalUsage"]=coldTerminalUsage
    record_owned_closure(child)
    return child.returncode
  finally:signal.pthread_sigmask(signal.SIG_SETMASK,old)
  if time.monotonic()>=end:raise subprocess.TimeoutExpired(label,seconds)
  cold_budget(label,child)
  time.sleep(min(0.2,max(0.0,end-time.monotonic())))

def cold_owned_query(command,label,seconds=20):
 index=len(ownedChildren)
 path=evidence/("cold-query-"+str(index)+".log")
 with path.open("x") as out:
  child=launch_owned(command,label,out,coldEnvironment)
  try:
   try:code=cold_wait_owned(child,label,seconds)
   except subprocess.TimeoutExpired:
    receipt.setdefault("coldQueryTimeouts",[]).append(label)
    code=terminate_own(child)
  except BaseException:
   terminate_own(child);raise
  finally:closure=record_owned_closure(child)
 raw=cold_checked_file(path,8*1024**2)
 assert closure["verified"] and code==0,{"label":label,"code":code,"closure":closure,"log":str(path)}
 return raw.decode()

def cold_git(path,args):
 prefix=["/usr/bin/env","GIT_ALLOW_PROTOCOL=","GIT_NO_LAZY_FETCH=1","GIT_NO_REPLACE_OBJECTS=1",
  "GIT_OPTIONAL_LOCKS=0","GIT_CONFIG_SYSTEM=/dev/null","GIT_CONFIG_GLOBAL=/dev/null",
  "/usr/bin/git","-c","protocol.allow=never","-c","core.fsmonitor=false","-c","gc.auto=0","-C",str(path)]
 return cold_owned_query(prefix+args,"Cold read-only Git: "+" ".join(args)).strip()

def cold_dependency_snapshot(label):
 checkouts=cache/"checkouts";scratch_repos=cache/"repositories";cached_repos=downloads/"repositories"
 for p in [evidence,evidence/"private-cache",cache,downloads,checkouts,scratch_repos,cached_repos]:
  cold_private_directory(p)
 check=[p for p in checkouts.iterdir() if p.is_dir() and not p.is_symlink()]
 scratch=[p for p in scratch_repos.iterdir() if p.is_dir() and not p.is_symlink()]
 cached=[p for p in cached_repos.iterdir() if p.is_dir() and not p.is_symlink()]
 assert len(check)==len(scratch)==len(cached)==1,"one original remote dependency, no guessed cache-name suffix"
 current=check[0];repository=scratch[0];cached_repository=cached[0]
 assert set(p.name for p in checkouts.iterdir())=={current.name}
 directories={}
 for p in [current,current/".git",current/".git/objects",current/".git/objects/info",
           repository,repository/"objects",repository/"objects/info",repository/"objects/pack",
           cached_repository,cached_repository/"objects",cached_repository/"objects/info",cached_repository/"objects/pack"]:
  directories[str(p)]=cold_private_directory(p)
 assert not os.path.lexists(current/".git/commondir")
 assert not os.path.lexists(repository/"objects/info/alternates")
 assert not os.path.lexists(cached_repository/"objects/info/alternates")
 assert cold_git(current,["rev-parse","--is-bare-repository"])=="false"
 origin=cold_git(current,["config","--local","--get-all","remote.origin.url"])
 assert origin==str(repository)
 alternate=current/".git/objects/info/alternates";alternate_binding=None
 if os.path.lexists(alternate):
  raw=cold_checked_file(alternate,65536)
  assert raw==(str(repository/"objects")+"\n").encode()
  alternate_binding={"path":str(alternate),"literal":raw.decode(),"sha256":hashlib.sha256(raw).hexdigest()}
 head=cold_git(current,["rev-parse","HEAD"]);tree=cold_git(current,["rev-parse","HEAD^{tree}"])
 assert head==expectedKit and cold_git(current,["status","--porcelain=v1","--untracked-files=all"])==""
 repositories={}
 for role,path in [("scratch",repository),("cache",cached_repository)]:
  assert cold_git(path,["rev-parse","--is-bare-repository"])=="true"
  url=cold_git(path,["config","--local","--get-all","remote.origin.url"])
  assert url=="https://github.com/davidpovarsky/TorahInspectorKit.git"
  assert cold_git(path,["rev-parse",expectedKit+"^{tree}"])==tree
  config=cold_checked_file(path/"config",65536)
  repositories[role]={"path":str(path),"origin":url,"tree":tree,"configSHA256":hashlib.sha256(config).hexdigest()}
 tracked={}
 raw_tree=cold_git(current,["ls-tree","-rz","--full-tree","HEAD"]).encode()
 for row in raw_tree.split(b"\0"):
  if not row:continue
  desc,name=row.split(b"\t",1);mode,kind,sha=desc.decode().split(" ")
  name=name.decode();assert kind=="blob" and mode in ("100644","100755")
  assert name not in tracked and not pathlib.PurePosixPath(name).is_absolute() and ".." not in pathlib.PurePosixPath(name).parts
  tracked[name]={"mode":mode,"gitBlob":sha}
 assert tracked==COLD_KIT_GIT_INPUTS["files"] and set(tracked)==set(expectedDependency)
 actual={}
 members=set()
 for p in current.rglob("*"):
  rel=p.relative_to(current)
  if ".git" in rel.parts:continue
  st=p.lstat()
  if stat.S_ISDIR(st.st_mode):continue
  assert stat.S_ISREG(st.st_mode) and not p.is_symlink()
  name=str(rel);members.add(name);data=cold_checked_file(p)
  assert name in expectedDependency
  assert len(data)==expectedDependency[name]["size"] and hashlib.sha256(data).hexdigest()==expectedDependency[name]["sha256"]
  assert hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()==tracked[name]["gitBlob"]
  assert bool(st.st_mode&0o111)==(tracked[name]["mode"]=="100755")
  assert st.st_mode&0o400 and not st.st_mode&0o7000 and st.st_uid==os.geteuid()
  actual[name]={"size":len(data),"sha256":hashlib.sha256(data).hexdigest(),"mode":stat.S_IMODE(st.st_mode),
   "gitBlob":tracked[name]["gitBlob"]}
 assert len(actual)==417 and members==set(tracked)
 value={"path":str(current),"head":head,"tree":tree,"files":actual,"directories":directories,
  "checkoutOrigin":origin,"alternate":alternate_binding,"repositories":repositories,
  "gitReadNetworkDenied":True,"noForeignOrNestedAlternates":True}
 (evidence/(label+"-cold-dependency.json")).write_text(json.dumps(value,sort_keys=True,indent=2))
 return current,value

def cold_bundle_copy_budget(bundle):
 started=time.monotonic();nodes=0;required=0
 unit=max(4096,int(os.statvfs(evidence).f_frsize))
 stack=[bundle]
 while stack:
  assert time.monotonic()-started<8 and nodes<100000
  p=stack.pop();st=p.lstat();nodes+=1
  assert stat.S_ISDIR(st.st_mode) or stat.S_ISREG(st.st_mode) or stat.S_ISLNK(st.st_mode)
  required+=unit
  if stat.S_ISDIR(st.st_mode):
   with os.scandir(p) as it:
    for entry in it:
     stack.append(pathlib.Path(entry.path))
     assert nodes+len(stack)<=100000
  else:required+=((st.st_size+unit-1)//unit)*unit
 sample=cold_budget("before-sealed-bundle-copy",force=True)
 observed=sample["currentAllocatedObservation"]
 assert max(observed["allocatedBytes"],observed["logicalBytes"])+required+32*1024**2<=COLD_DISK
 assert shutil.disk_usage(evidence).free-required>=requiredBytes-COLD_DISK+32*1024**2
 return {"nodes":nodes,"allocationUnit":unit,"roundedCopyUpperForecastBytes":required,
  "metadataReserveBytes":32*1024**2,"currentObserved":observed,
  "claim":"Finite pre-copy admission estimate; actual allocation is checked again after copy."}
