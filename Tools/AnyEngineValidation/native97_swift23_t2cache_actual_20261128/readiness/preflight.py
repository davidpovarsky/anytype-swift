import os,stat,hashlib,json,resource,time,signal,re
from pathlib import Path
resource.setrlimit(resource.RLIMIT_CORE,(0,0))
resource.setrlimit(resource.RLIMIT_FSIZE,(0,0))
resource.setrlimit(resource.RLIMIT_CPU,(10,10))
resource.setrlimit(resource.RLIMIT_AS,(256<<20,256<<20))
def timeout(signum,frame): raise RuntimeError("bounded prerequisite read deadline")
signal.signal(signal.SIGALRM,timeout)
signal.alarm(20)
PINS=json.loads("[[\"/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/qualify_native97.py\",184363,\"f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3\"],[\"/mnt/development/projects/evidence/pinkha-e-swift23-native97-t2cache-preparation-20261128-attempt1/qualify_swift23.py\",108780,\"6e3a2d2c55cf3476c594401e2591a5ed0022e6c523d72e73da1fe644eab22d31\"],[\"/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/SOURCE_PREPARATION.json\",4633,\"f45785bfd5675ef04ea6ecc57ee01ff12af247375cd904adbb2280a3937be745\"],[\"/mnt/development/projects/evidence/pinkha-e-swift23-native97-t2cache-preparation-20261128-attempt1/SOURCE_PREPARATION.json\",4633,\"f45785bfd5675ef04ea6ecc57ee01ff12af247375cd904adbb2280a3937be745\"],[\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/receipt.json\",5154,\"e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a\"],[\"/mnt/development/projects/evidence/pinkha-e-mock-dependency-20261127/default-install1/receipt.json\",9332,\"2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20\"],[\"/mnt/development/projects/evidence/pinkha-e-historical-native-binary-custody-20261128-attempt1/result.json\",47054,\"3fc3a93c7bcb799b11618f77af13c5c56d81c7f74a04afc67f208bda02c84f38\"],[\"/mnt/development/projects/evidence/pinkha-e-native7-closure-audit-20261128-attempt1/receipt.json\",2444,\"7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c\"]]")
ROOTS=json.loads("[\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\",\"/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt9-20261127\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/swift-attempt2\",\"/mnt/development/projects/caches/pinkha-e-final-engine-swift-attempt2-20261127\"]")
CACHE=Path("/mnt/development/projects/caches/pinkha-w1-t2-go-cache-20261127")
EXPECTED_CACHE=[2064,168240,16832,0,0]
def require(x,m):
 if not x: raise RuntimeError(m)
def identity(s):
 return {"device":s.st_dev,"inode":s.st_ino,"mode":s.st_mode,"uid":s.st_uid,"gid":s.st_gid,"nlink":s.st_nlink,"bytes":s.st_size,"atimeNS":s.st_atime_ns,"mtimeNS":s.st_mtime_ns,"ctimeNS":s.st_ctime_ns}
def physical_parent(p):
 q=Path("/")
 for part in p.parts[1:-1]:
  q=q/part
  require(stat.S_ISDIR(q.lstat().st_mode),"physical declared parent: "+str(q))
result={"status":"FAIL","sourceControlRows":[],"newNamespacesAbsent":[],"errors":[],"children":0,"writes":0,"compilerInvocations":0,"nativeProcesses":0,"targetImports":0,"targetExecutions":0,"completeSourceAndArchiveChecksRemainInsideOriginalController":True}
total=0
try:
 require(os.geteuid()==0 and os.uname().nodename=="torah-social","authorized Oracle host")
 for name,size,digest in PINS:
  p=Path(name);physical_parent(p)
  before=p.lstat()
  require(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==size,"declared regular input: "+name)
  total+=size
  require(total<=512*1024,"finite total public-control read")
  fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
  try:
   require(identity(os.fstat(fd))==identity(before),"same declared input")
   chunks=[]; count=0
   while count<=size:
    chunk=os.read(fd,min(65536,size+1-count))
    if not chunk:break
    chunks.append(chunk);count+=len(chunk)
   raw=b"".join(chunks)
   require(len(raw)==size and hashlib.sha256(raw).hexdigest()==digest,"whole exact control: "+name)
   require(identity(os.fstat(fd))==identity(before)==identity(p.lstat()),"unchanged NOATIME control: "+name)
  finally:os.close(fd)
  row={"path":name,"bytes":size,"sha256":digest,"identity":identity(before)}
  if p.suffix==".json":
   value=json.loads(raw);row["status"]=value.get("status")
   if p.name=="SOURCE_PREPARATION.json":
    require(value["compilerInvocations"]==value["targetImports"]==value["targetExecutions"]==value["testsRun"]==value["nativeProcesses"]==0,"source-only preparation")
    require(len(value["sources"])==2,"exact preparation sources")
    if "sourcePreparationRaw" not in result:result["sourcePreparationRaw"]=raw.decode()
  result["sourceControlRows"].append(row)
 physical_parent(CACHE)
 cache=CACHE.lstat()
 require(stat.S_ISDIR(cache.st_mode) and [cache.st_dev,cache.st_ino,cache.st_mode,cache.st_uid,cache.st_gid]==EXPECTED_CACHE,"exact current selected T2 owner")
 result["cacheOwner"]=identity(cache)
 for name in ROOTS:
  p=Path(name);physical_parent(p)
  require(not os.path.lexists(p),"preserve existing runtime/build namespace: "+name)
  result["newNamespacesAbsent"].append(name)
 with open("/proc/meminfo","rb") as stream:mem=stream.read(16385)
 require(len(mem)<=16384,"bounded memory metadata")
 found=[line.split() for line in mem.splitlines() if line.startswith(b"MemAvailable:")]
 require(len(found)==1 and len(found[0])==3 and found[0][0]==b"MemAvailable:" and found[0][2]==b"kB" and found[0][1].isdigit(),"one bounded MemAvailable value")
 result["memAvailableBytes"]=int(found[0][1])*1024
 result["freeBytes"]={p:os.statvfs(p).f_bavail*os.statvfs(p).f_frsize for p in ("/","/mnt/development")}
 result["observedUTC"]=time.strftime("%Y-%m-%dT%H:%M:%SZ",time.gmtime())
 result["requirements"]={"rootStrictlyAboveBytes":2281701376,"developmentStrictlyAboveBytes":1577058304,"memoryAtLeastBytes":3221225472}
 require(result["freeBytes"]["/"]>2281701376,"original native ROOT admission")
 require(result["freeBytes"]["/mnt/development"]>1577058304,"original native DEV admission")
 require(result["memAvailableBytes"]>=3221225472,"original native initial MemAvailable >=3GiB")
 result["status"]="PASS_PUBLIC_PREREQUISITE_PINS_AND_FRESH_NATIVE_RESOURCE_GATE"
except BaseException as e:result["errors"].append({"type":type(e).__name__,"message":str(e)})
finally:signal.alarm(0)
print(json.dumps(result,sort_keys=True,allow_nan=False))
raise SystemExit(0 if result["status"].startswith("PASS_") else 1)
