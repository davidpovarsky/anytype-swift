import os,stat,hashlib,json,time
from pathlib import Path
start=time.monotonic();total=0
ROOT=Path("/var/lib/pinkha-w1-structural-component-20261128-attempt1")
QUAL=Path("/var/lib/pinkha-w1-structural-component-20261128-retained-qualification1")
def need(v,m):
 if not v:raise RuntimeError(m)
def ident(s):return [str(getattr(s,k)) for k in ("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_atime_ns","st_mtime_ns","st_ctime_ns")]
def read(p,n,sha):
 global total
 p=Path(p);need(time.monotonic()-start<20 and (p.is_relative_to(ROOT) or p.is_relative_to(QUAL)) and p.resolve()==p,"finite physical evidence path")
 f=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
 try:
  before=os.fstat(f);need(stat.S_ISREG(before.st_mode) and before.st_nlink==1 and before.st_size==n and n<=2097152,"bounded original evidence")
  chunks=[];count=0
  while count<=n:
   b=os.read(f,min(1048576,n+1-count))
   if not b:break
   chunks.append(b);count+=len(b)
  raw=b"".join(chunks);need(len(raw)==n and hashlib.sha256(raw).hexdigest()==sha and ident(before)==ident(os.fstat(f))==ident(p.lstat()),"whole evidence stable")
  total+=n;need(total<=5242880,"finite evidence total")
  return {"path":str(p),"bytes":n,"sha256":sha,"identityExact":ident(before),"raw":raw.decode("utf-8")}
 finally:os.close(f)
q=read(QUAL/"receipt.json",17238,"319c178b1cc009f294ce6734caafbe5fedea5307a3ac4e3afcce3f6b97bc2cad")
proof=json.loads(q["raw"])
exclude={"controller.py","source-packet.json","owned_commands.py","structural_build_readonly.py"}
items=[q]
for x in proof["retainedProofInputs"]:
 p=Path(x["path"]);relative=p.relative_to(ROOT)
 if relative.parts[0]=="binaries" or str(relative) in exclude:continue
 items.append(read(p,x["bytes"],x["sha256"]))
import base64,zlib,sys
body=json.dumps({"status":"PASS_WHOLE_RETAINED_STRUCTURAL_TEXT_EVIDENCE_READ","children":0,"writes":0,"files":items,"bytes":total},sort_keys=True).encode()
compressed=zlib.compress(body,9);encoded=base64.b64encode(compressed).decode("ascii")
index=int(sys.argv[1]);size=60000
need(index>=0 and index*size<len(encoded),"bounded requested response chunk")
print(json.dumps({"status":"PASS_BOUNDED_COMPRESSED_EVIDENCE_CHUNK","index":index,"chunkSize":size,"encodedBytes":len(encoded),"compressedBytes":len(compressed),"rawBytes":len(body),"rawSHA256":hashlib.sha256(body).hexdigest(),"compressedSHA256":hashlib.sha256(compressed).hexdigest(),"chunk":encoded[index*size:(index+1)*size],"children":0,"writes":0},sort_keys=True))
