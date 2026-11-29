import os,sys,stat,time,json,hashlib,base64,collections,resource
START=time.monotonic()
LOWER="/mnt/development/projects/caches/pinkha-e-final-engine-runtime-attempt10-20261127/cache-upper"
EXPECTED=[2064,185102,16832,0,0]
PARENT="/var/lib"
DEST=PARENT+"/pinkha-e-failed-native10-plain-copy-20261129-attempt1"
ROOT_FLOOR=2281701376
DEV_FLOOR=1577058304
FLAGS=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
def require(v,m):
 if not v:raise RuntimeError(m)
def meta(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def canonical(v):return json.dumps(v,sort_keys=True,separators=(",",":"),ensure_ascii=True,allow_nan=False).encode()
def check():
 require(time.monotonic()-START<20,"finite 20 second metadata-only census")
 require(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024<256*1024*1024,"256 MiB observer memory cap")
def physical(path):
 cur="/"
 rows=[]
 for name in path.split("/")[1:]:
  if not name:continue
  cur=os.path.join(cur,name);s=os.lstat(cur)
  require(stat.S_ISDIR(s.st_mode),"physical directory component")
  rows.append([cur,meta(s)[:5]])
 return rows
def attrs(fd):
 names=sorted(os.listxattr(fd));out=[]
 require(len(names)<=32,"bounded xattr names")
 for name in names:
  value=os.getxattr(fd,name)
  require(len(value)<=65536,"bounded xattr value")
  out.append([name,base64.b64encode(value).decode()])
 require(sorted(os.listxattr(fd))==names,"xattr names stable")
 return out
def scan():
 result={};counts=collections.Counter();logical=0;charged=0
 def walk(fd,rel,depth):
  nonlocal logical,charged
  check();require(depth<=4,"bounded depth")
  before=meta(os.fstat(fd));kind="directory" if stat.S_ISDIR(before[2]) else "file"
  require(stat.S_ISDIR(before[2]) or stat.S_ISREG(before[2]),"ordinary directory or file")
  require(before[3:5]==[0,0],"retained owned cache owner")
  if kind=="file":require(before[5]==1,"single-link source file")
  require(not(before[2]&0o7022),"no special or write-exposed source mode")
  x=attrs(fd);names=sorted(os.listdir(fd)) if kind=="directory" else []
  result[rel]={"kind":kind,"metadata":before,"xattrs":x,"names":names}
  require(len(result)<=8000,"8000-entry bound")
  counts[kind]+=1;logical+=before[6];charged+=before[7]*512
  for name in names:
   require(name not in (".","..") and "/" not in name and "\x00" not in name,"one relative child")
   s=os.stat(name,dir_fd=fd,follow_symlinks=False)
   require(stat.S_ISDIR(s.st_mode) or stat.S_ISREG(s.st_mode),"no symlink or special child")
   child=os.open(name,FLAGS|(os.O_DIRECTORY if stat.S_ISDIR(s.st_mode) else 0),dir_fd=fd)
   try:
    require(meta(os.fstat(child))==meta(s),"opened child identity")
    walk(child,name if rel=="." else rel+"/"+name,depth+1)
    require(meta(os.stat(name,dir_fd=fd,follow_symlinks=False))==meta(s),"child metadata stable")
   finally:os.close(child)
  require(meta(os.fstat(fd))==before and attrs(fd)==x,"entry full11 and xattrs unchanged")
  if kind=="directory":require(sorted(os.listdir(fd))==names,"complete child names unchanged")
 fd=os.open(LOWER,FLAGS|os.O_DIRECTORY)
 try:
  require(meta(os.fstat(fd))[:5]==EXPECTED,"fixed retained lower identity")
  walk(fd,".",0)
 finally:os.close(fd)
 return result,dict(counts),logical,charged
observation={"schema":"pinkha-native10-lower-xattr-preflight-v1","source":LOWER,"candidate":DEST,"payloadBytesRead":0,"filesWritten":0,"children":0,"processSignals":0}
try:
 observation["ancestors"]=physical(LOWER)
 parent_before=os.lstat(PARENT);require(stat.S_ISDIR(parent_before.st_mode) and parent_before.st_uid==parent_before.st_gid==0,"physical candidate parent root owner")
 observation["candidateParentOwner"]=meta(parent_before)[:5]
 observation["candidateParentAncestors"]=physical(PARENT)
 try:os.lstat(DEST)
 except FileNotFoundError:observation["candidateAbsent"]=True
 else:raise RuntimeError("preserve already-existing candidate")
 first,counts,logical,charged=scan()
 second,counts2,logical2,charged2=scan()
 require(first==second and counts==counts2 and logical==logical2 and charged==charged2,"whole finite source census unchanged")
 encoded=canonical(first)
 patterns=collections.Counter();pername={};examples={}
 for rel,item in first.items():
  key=canonical(item["xattrs"]).decode();patterns[key]+=1
  for name,value in item["xattrs"]:
   decoded=base64.b64decode(value);r=pername.setdefault(name,{"entries":0,"maxBytes":0,"distinctValues":set(),"examples":[]})
   r["entries"]+=1;r["maxBytes"]=max(r["maxBytes"],len(decoded));r["distinctValues"].add(value)
   if len(r["examples"])<3 and value not in [x["valueBase64"] for x in r["examples"]]:r["examples"].append({"relativePath":rel,"valueBase64":value})
 for name,r in pername.items():r["distinctValueCount"]=len(r.pop("distinctValues"))
 name_patterns=collections.Counter(tuple(x[0] for x in item["xattrs"]) for item in first.values())
 require(len(name_patterns)<=32,"bounded distinct xattr name groups")
 observation.update(status="PASS_METADATA_XATTR_PREFLIGHT_ONLY",counts=counts,entries=len(first),logicalAllEntriesBytes=logical,chargedAllEntriesBytes=charged,rootMetadata=first["."]["metadata"],censusCanonicalBytes=len(encoded),censusSHA256=hashlib.sha256(encoded).hexdigest(),allNamesMetadataXattrsUnchanged=True,attributePatterns=[{"xattrs":json.loads(k),"entries":v} for k,v in sorted(patterns.items())[:8]],attributePatternCount=len(patterns),attributePatternsComplete=len(patterns)<=8,attributePatternsSHA256=hashlib.sha256(canonical(dict(patterns))).hexdigest(),attributeNameGroups=[{"names":list(k),"entries":v} for k,v in sorted(name_patterns.items())],attributesByName=pername)
 observation["candidateParentOwnerUnchanged"]=meta(os.lstat(PARENT))[:5]==meta(parent_before)[:5]
 require(observation["candidateParentOwnerUnchanged"],"destination parent identity unchanged")
 for label,path in (("rootFreeBytes","/"),("developmentFreeBytes","/mnt/development")):
  v=os.statvfs(path);observation[label]=v.f_bavail*v.f_frsize
 observation["rootRequiredNativeAdmissionBytes"]=ROOT_FLOOR
 observation["developmentRequiredNativeAdmissionBytes"]=DEV_FLOOR
 observation["projectedRootFreeAfterObservedChargedCopyBytes"]=observation["rootFreeBytes"]-charged
 observation["projectedDevelopmentFreeAfterObservedChargedCopyBytes"]=observation["developmentFreeBytes"]-charged
 observation["elapsedSeconds"]=time.monotonic()-START
 print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)
except BaseException as e:
 observation.update(status="FAIL_METADATA_XATTR_PREFLIGHT_PRESERVED",error={"type":type(e).__name__,"message":str(e)},elapsedSeconds=time.monotonic()-START)
 print(json.dumps(observation,sort_keys=True,allow_nan=False),flush=True)
 raise SystemExit(1)
