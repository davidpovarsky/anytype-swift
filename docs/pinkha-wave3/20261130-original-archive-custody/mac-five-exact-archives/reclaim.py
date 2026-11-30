import os,sys,json,time,hashlib,stat,signal,fcntl,shutil,pathlib
sys.dont_write_bytecode=True
EXPECTED=json.loads("[{\"label\":\"app1\",\"path\":\"/Users/m1/builds/pinkha-current-app-run-46332579136-20261130-1/app.evidence.original.zip\",\"bytes\":443462255,\"sha256\":\"1e8ffcee3988ac24bb0594f78191443588d5e13b41963bd6407950131ba89ae8\",\"artifactID\":15339595115,\"ownerPrivateDurableSave\":\"succeeded\",\"localVerifiedCopy\":\"/workspace/scratch/ae335eba85e3/root/app-archive-offload-20261130/pinkha-app1-evidence-46332579136.zip\",\"ownerPrivateName\":\"pinkha-app1-evidence-46332579136.zip\"},{\"label\":\"app2\",\"path\":\"/Users/m1/builds/pinkha-current-app-run-46341280621-20261130-1/app.evidence.original.zip\",\"bytes\":444983445,\"sha256\":\"7ddf2dd2ffcb8e5907f7ef03a008e91d0090932b5bf230d47be33de907083abe\",\"artifactID\":15343111508,\"ownerPrivateDurableSave\":\"succeeded\",\"localVerifiedCopy\":\"/workspace/scratch/ae335eba85e3/root/app-archive-offload-20261130/pinkha-app2-evidence-46341280621.zip\",\"ownerPrivateName\":\"pinkha-app2-evidence-46341280621.zip\"},{\"label\":\"app3\",\"path\":\"/Users/m1/builds/pinkha-current-app-run-46346122871-20261130-1/app.evidence.original.zip\",\"bytes\":445810384,\"sha256\":\"1f0144f25f9467d4d45d3997bb89e492e48853f60244d786a362faa99a075314\",\"artifactID\":15344658787,\"ownerPrivateDurableSave\":\"succeeded\",\"localVerifiedCopy\":\"/workspace/scratch/ae335eba85e3/root/app-archive-offload-20261130/pinkha-app3-evidence-46346122871.zip\",\"ownerPrivateName\":\"pinkha-app3-evidence-46346122871.zip\"},{\"label\":\"app4\",\"path\":\"/Users/m1/builds/pinkha-current-app-run-46349827990-20261130-1/app.evidence.original.zip\",\"bytes\":446027128,\"sha256\":\"a5a8ded33a7f16de3605a40c12abd55244533d728bfcc89aa4bf5c8b737089cf\",\"artifactID\":15347231588,\"ownerPrivateDurableSave\":\"succeeded\",\"localVerifiedCopy\":\"/workspace/scratch/ae335eba85e3/root/app-archive-offload-20261130/pinkha-app4-evidence-46349827990.zip\",\"ownerPrivateName\":\"pinkha-app4-evidence-46349827990.zip\"},{\"label\":\"app5\",\"path\":\"/Users/m1/builds/pinkha-current-app-run-46353993787-20261130-1/app.evidence.original.zip\",\"bytes\":446403381,\"sha256\":\"7c620b39381363d1ce1c02adf70181499ac836e1cd3413e868144adcd287ccf3\",\"artifactID\":15347809228,\"ownerPrivateDurableSave\":\"succeeded\",\"localVerifiedCopy\":\"/workspace/scratch/ae335eba85e3/root/app-archive-offload-20261130/pinkha-app5-evidence-46353993787.zip\",\"ownerPrivateName\":\"pinkha-app5-evidence-46353993787.zip\"}]")
START=time.monotonic()
FLOOR=128*1024**2
R={"schema":"pinkha-root-exact-redundant-five-archive-reclamation-v1","status":"QUALIFYING","archiveCount":5,"recoveryBasis":"Whole-hash-verified local copies and succeeded owner-private permanent copies; original unexpired GitHub artifacts additionally retained","writes":"unlink only the five fully-qualified root-owned ZIP copies","children":0,"otherFilesDeleted":0,"directoriesDeleted":0,"validated":[],"removed":[],"locks":[],"failure":None}
LOCKS=[];FILES=[]
def require(x,m):
 if not x:raise RuntimeError(m)
def meta(s):
 return {k:getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns","st_blocks")}
def deadline(*_):raise TimeoutError("120-second exact-five archive operation deadline")
signal.signal(signal.SIGALRM,deadline);signal.alarm(120)
try:
 require(sys.platform=="darwin" and os.uname().machine=="arm64" and (os.geteuid(),os.getegid())==(501,20),"exact original Mac owner")
 require(len(EXPECTED)==5 and len({x["path"] for x in EXPECTED})==5,"finite original paths")
 R["freeBefore"]=shutil.disk_usage("/Users/m1/builds").free
 require(R["freeBefore"]>=FLOOR,"read/unlink control safety floor")
 for name in ("/Users/m1/caches/.scaleway-cache-maintenance.lock","/Users/m1/caches/hanlin-two-wave-native-app.lock"):
  s=os.lstat(name);require(stat.S_ISREG(s.st_mode) and s.st_uid==501 and s.st_gid==20 and s.st_size==0 and s.st_nlink==1,"original lock identity")
  fd=os.open(name,os.O_RDWR|os.O_NOFOLLOW)
  try:fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
  except BaseException:os.close(fd);raise
  LOCKS.append((name,fd,meta(s)))
 for item in EXPECTED:
  p=pathlib.Path(item["path"]);require(p.name=="app.evidence.original.zip" and p.parent.parent==pathlib.Path("/Users/m1/builds") and p.parent.name.startswith("pinkha-current-app-run-") and p.parent.name.endswith("-20261130-1"),"exact own archive namespace")
  require(str(p.resolve(strict=True))==str(p) and item["ownerPrivateDurableSave"]=="succeeded","physical preserved original")
  parent=os.open(str(p.parent),os.O_RDONLY|os.O_NOFOLLOW|getattr(os,"O_DIRECTORY",0))
  require(stat.S_ISDIR(os.fstat(parent).st_mode),"physical parent directory")
  fd=os.open(p.name,os.O_RDONLY|os.O_NOFOLLOW,dir_fd=parent)
  try:
   fcntl.flock(fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
   s=os.fstat(fd);old=meta(s)
   require(stat.S_ISREG(s.st_mode) and s.st_uid==501 and s.st_gid==20 and s.st_nlink==1 and s.st_size==item["bytes"],"exact regular original")
   require(meta(os.stat(p.name,dir_fd=parent,follow_symlinks=False))==old,"same original directory entry")
   sha=hashlib.sha256();count=0
   while True:
    require(time.monotonic()-START<110,"leave explicit unlink/closure margin")
    chunk=os.read(fd,1024**2)
    if not chunk:break
    count+=len(chunk);require(count<=item["bytes"],"original grew")
    sha.update(chunk)
   require(count==item["bytes"] and sha.hexdigest()==item["sha256"] and meta(os.fstat(fd))==old and meta(os.stat(p.name,dir_fd=parent,follow_symlinks=False))==old,"whole original matches preserved copy")
   FILES.append((item,p,parent,fd,old));R["validated"].append({"path":str(p),"bytes":count,"sha256":sha.hexdigest(),"metadata":old,"ownerPrivateDurableSave":"succeeded"})
  except BaseException:
   os.close(fd);os.close(parent);raise
 require(len(FILES)==5,"all five validate before first unlink")
 for item,p,parent,fd,old in FILES:
  require(meta(os.fstat(fd))==old and meta(os.stat(p.name,dir_fd=parent,follow_symlinks=False))==old,"original unchanged at unlink boundary")
  os.unlink(p.name,dir_fd=parent)
  require(os.fstat(fd).st_nlink==0 and not os.path.lexists(str(p)),"exact owned entry removed")
  R["removed"].append({"path":str(p),"bytes":item["bytes"],"sha256":item["sha256"],"allocatedBytes":old["st_blocks"]*512})
 R["status"]="PASS_FIVE_PRESERVED_REDUNDANT_COPIES_REMOVED"
except BaseException as e:
 R["status"]="FAIL_PRESERVED_COPIES";R["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
 for item,p,parent,fd,old in reversed(FILES):
  fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd);os.close(parent)
 for name,fd,old in reversed(LOCKS):
  after=meta(os.fstat(fd));fcntl.flock(fd,fcntl.LOCK_UN);os.close(fd)
  R["locks"].append({"path":name,"before":old,"after":after,"unchanged":old==after,"released":True})
  if old!=after:R["status"]="FAIL_LOCK_METADATA_CHANGED"
 R["logicalBytesRemoved"]=sum(x["bytes"] for x in R["removed"])
 R["allocatedBytesRemoved"]=sum(x["allocatedBytes"] for x in R["removed"])
 R["freeAfter"]=shutil.disk_usage("/Users/m1/builds").free
 R["elapsedSeconds"]=time.monotonic()-START;R["finishedUnix"]=time.time()
 print(json.dumps(R,sort_keys=True),flush=True)
sys.exit(0 if R["status"]=="PASS_FIVE_PRESERVED_REDUNDANT_COPIES_REMOVED" else 1)
