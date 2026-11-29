import os,json,hashlib,base64,time,stat
FILES=[{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt4/receipt.json","full11":["2064","1070551","33152","0","0","1","4451","16","1795891405987056387","1795747982580923179","1795768918451790407"],"bytes":4451},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt4/binary.json","full11":["2064","1070379","33152","0","0","1","105","8","1795891405981056353","1795747966254030812","1795768917807786702"],"bytes":105},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt5/receipt.json","full11":["2064","1070667","33152","0","0","1","7566","16","1795891407752066601","1795749468135609762","1795768918846792680"],"bytes":7566},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-core-attempt5/binary.json","full11":["2064","1070557","33152","0","0","1","105","8","1795891407744066555","1795749446145434730","1795768918482790586"],"bytes":105},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-byte-attempt1/receipt.json","full11":["2064","978392","33152","0","0","1","2654","8","1795891407613065797","1795751005464720597","1795768917139782859"],"bytes":2654},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/rpc-byte-attempt1/binary.json","full11":["2064","978389","33152","0","0","1","105","8","1795891407607065762","1795750992900345497","1795768917008782106"],"bytes":105},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/plan_rpc_cache_actions.py","full11":["2064","722934","33188","0","0","1","3066","8","1795891407820066995","1795745599651772910","1795768916999782054"],"bytes":3066},{"path":"/mnt/development/projects/evidence/pinkha-e-engine-retained-root-relocation-20261127/retained/current8ac/compress_failed_products.py","full11":["2064","722930","33188","0","0","1","5064","16","1795891408024068175","1795743878968467346","1795768916986781979"],"bytes":5064}]
fds=[]
def full(s):
 return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blksize,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]
def meta(s):
 return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]]
def eleven(s):
 return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]]
def actual11(s):
 return [str(x) for x in [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_blocks,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns]]
def own(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid]
def opened(path,directory=False):
 parts=path.split("/")[1:]
 fd=os.open("/",os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC);fds.append(fd)
 lineage=[{"path":"/","owner5":own(os.fstat(fd))}]
 for i,name in enumerate(parts):
  flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC
  if i<len(parts)-1 or directory:flags|=os.O_DIRECTORY
  new=os.open(name,flags,dir_fd=fd);fds.append(new);fd=new
  lineage.append({"path":"/"+"/".join(parts[:i+1]),"owner5":own(os.fstat(fd))})
 return fd,lineage
result={"schema":"pinkha-w1-rpc-original-receipts-capture-v1","rows":[],"payloadBytesRead":0,"children":0,"targetWrites":0}
try:
 for item in FILES:
  fd,lineage=opened(item["path"]);before=actual11(os.fstat(fd))
  if before!=item["full11"] or not stat.S_ISREG(os.fstat(fd).st_mode):raise RuntimeError("actual known source identity")
  n=item["bytes"]; chunks=[];total=0
  while total<=n:
   b=os.read(fd,min(8192,n+1-total))
   if not b:break
   chunks.append(b);total+=len(b)
  raw=b"".join(chunks);after=actual11(os.fstat(fd));named=actual11(os.stat(item["path"],follow_symlinks=False))
  if total!=n or before!=after or after!=named:raise RuntimeError("complete original changed")
  result["payloadBytesRead"]+=total
  result["rows"].append({"path":item["path"],"bytes":total,"sha256":hashlib.sha256(raw).hexdigest(),"gitBlob":hashlib.sha1(b"blob "+str(total).encode()+b"\0"+raw).hexdigest(),"base64":base64.b64encode(raw).decode(),"full11":before})
 result["status"]="PASS_ORIGINAL_RECEIPTS_ONLY_NO_BINARY_PAYLOAD_OR_RETIREMENT"
finally:
 errors=[]
 for fd in reversed(fds):
  try:os.close(fd)
  except OSError as e:errors.append(str(e))
 result["allOwnedFDsClosed"]=not errors;result["closeErrors"]=errors
 print(json.dumps(result,separators=(",",":")),flush=True)
