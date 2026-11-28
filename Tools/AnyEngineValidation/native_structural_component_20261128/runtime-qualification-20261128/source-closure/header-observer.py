import os,stat,json,hashlib
from pathlib import Path
def ident(s):return [str(x) for x in (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_atime_ns,s.st_mtime_ns,s.st_ctime_ns)]
def rd(path,cap,sha=None):
 f=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  s=os.fstat(f)
  if not stat.S_ISREG(s.st_mode) or s.st_nlink!=1 or s.st_size>cap:raise RuntimeError("bounded ordinary input")
  b=b"";left=s.st_size+1
  while left:
   p=os.read(f,min(65536,left))
   if not p:break
   b+=p;left-=len(p)
  h=hashlib.sha256(b).hexdigest()
  if len(b)!=s.st_size or (sha and h!=sha) or ident(s)!=ident(os.fstat(f)) or ident(s)!=ident(os.stat(path,follow_symlinks=False)):raise RuntimeError("stable exact read")
  return b,{"path":str(path),"bytes":len(b),"sha256":h,"identityExact":ident(s)}
 finally:os.close(f)
manifest,mi=rd("/var/lib/pinkha-w1-structural-component-20261128-inputs2/source-inputs.json",2097152,"875c8a05f3b887d9e2f3fa5aa41e7a98196e637838862cb680bfa8ee9f5adfdb")
m=json.loads(manifest)
receipt,ri=rd("/var/lib/pinkha-w1-structural-component-20261128-inputs2/receipt.json",65536,"a01d2efdcfdd90aa2e2d7936e00cf71cc3b22a4ee1651bedeebcdff9c51d9c7f")
path=Path("/mnt/development/toolchains/go1.27.4/go/pkg/include")
fd=os.open(path,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
try:
 s=os.fstat(fd);names=[]
 with os.scandir(fd) as it:
  for e in it:
   if len(names)>=32:raise RuntimeError("bounded header entries")
   names.append(e.name)
 rows=[]
 for name in sorted(names):
  raw,row=rd(path/name,65536);rows.append(row)
 if ident(s)!=ident(os.fstat(fd)):raise RuntimeError("header directory stable")
finally:os.close(fd)
print(json.dumps({"status":"PASS_COMPILATION_INPUTS_AND_HEADERS_READ_ONLY","manifest":mi,"receipt":ri,"receiptRaw":receipt.decode(),"sourceCount":m["sourceCount"],"sourceBytes":m["sourceBytes"],"existingHeaderRows":[r for r in m["sources"] if r["path"].startswith(str(path)+"/")],"headers":rows,"headerDirectory":{"path":str(path),"identityExact":ident(s)},"children":0,"writes":0},sort_keys=True))
