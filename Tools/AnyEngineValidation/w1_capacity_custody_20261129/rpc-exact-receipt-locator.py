import os,stat,json,time
CACHE="/mnt/development/projects/caches"
EVIDENCE="/var/lib"
NAMES=["pinkha-e-cutover-rpc-core-attempt5-20261127","pinkha-e-cutover-rpc-core-attempt4-20261127","pinkha-e-cutover-rpc-byte-attempt1-20261127"]
fds=[];scans=[];start=time.monotonic()
def full(s):return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]]
def op(path):
 fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME);fds.append(fd)
 for x in path.split("/")[1:]:
  fd=os.open(x,os.O_RDONLY|os.O_DIRECTORY|os.O_CLOEXEC|os.O_NOFOLLOW|os.O_NOATIME,dir_fd=fd);fds.append(fd)
 return fd
def listing(path,cap,prefix=None):
 fd=op(path);before=full(os.fstat(fd));rows=[];seen=0
 with os.scandir(fd) as it:
  for e in it:
   seen+=1
   if seen>cap or time.monotonic()-start>4:raise RuntimeError("finite metadata bound")
   if prefix is not None and prefix not in e.name:continue
   s=e.stat(follow_symlinks=False)
   rows.append({"name":e.name,"type":"directory" if stat.S_ISDIR(s.st_mode) else "regular" if stat.S_ISREG(s.st_mode) else "other","full11":full(s)})
 after=full(os.fstat(fd))
 if before!=after:raise RuntimeError("directory changed")
 row={"path":path,"directoryFull11":before,"visitedNames":seen,"entries":sorted(rows,key=lambda x:x["name"])}
 scans.append(row);return row
result={"schema":"pinkha-w1-three-rpc-output-retention-locator-scan-v1","payloadBytesRead":0,"targetWrites":0,"children":0,"scans":scans}
try:
 for parent in ["/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt4","/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt5","/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-byte-attempt1","/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-cache-dry-plan1"]:
  matches=listing(parent,256,None)
  if len(matches["entries"])>64:raise RuntimeError("matched directories bound")
 result["status"]="PASS_METADATA_LOCATORS_ONLY_NO_RETIREMENT_AUTHORITY"
finally:
 errors=[]
 for fd in reversed(fds):
  try:os.close(fd)
  except OSError as e:errors.append(str(e))
 result["allOwnedFDsClosed"]=not errors;result["closeErrors"]=errors;result["seconds"]=time.monotonic()-start
 print(json.dumps(result,separators=(",",":")),flush=True)
