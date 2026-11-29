#!/usr/bin/env python3
"""Lossless local custody for precisely three failed native test products."""
import hashlib,json,lzma,os,shutil,stat,time
from pathlib import Path
ROOT=Path("/var/tmp/pinkha-e-cutover-current8ac-20261127")
DEST=ROOT/"failed-binary-custody1"
EXPECTED={
 "attempt2":"3ba222b442a51b0bbc4db4870e91ee2a8566e3b470e1e7c3d0f6a7eaa1863595",
 "attempt4":"a70f47994fb6aa54a7a2fb3be2f78b452b1fbbec7e45ca4a98daedb6f787a9f7",
 "attempt5":"5f3e679e98fbfaeef18a618b82a83ec2801a585821ccf1db34f67fb326325ce7"}
ACCEPTED=ROOT/"attempt6/cutover-core.test"
ACCEPTED_SHA="2c3481861959cbb26f486617c25709e5781575b574593349dedc5fac0f55811f"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
 return h.hexdigest()
def meta(p):
 s=p.lstat();return {"bytes":s.st_size,"mtimeNS":s.st_mtime_ns,"atimeNS":s.st_atime_ns,"mode":s.st_mode,"inode":s.st_ino,"device":s.st_dev,"links":s.st_nlink}
def save(p,v):
 raw=json.dumps(v,indent=2,sort_keys=True)+"\n"
 with p.open("x") as f:f.write(raw);f.flush();os.fsync(f.fileno())
def live(paths):
 hits=[]
 for p in Path("/proc").iterdir():
  if not p.name.isdigit() or int(p.name)==os.getpid():continue
  try:
   if os.readlink(p/"exe") in paths:hits.append(p.name)
   for fd in (p/"fd").iterdir():
    try:
     if os.readlink(fd) in paths:hits.append(p.name);break
    except (FileNotFoundError,ProcessLookupError):pass
  except (FileNotFoundError,ProcessLookupError):pass
 return sorted(set(hits))
def main():
 os.umask(0o077);assert not DEST.exists();DEST.mkdir(mode=0o700)
 originals={name:ROOT/name/"cutover-core.test" for name in EXPECTED}
 assert not live({str(p) for p in originals.values()})
 assert sha(ACCEPTED)==ACCEPTED_SHA
 accepted_meta=meta(ACCEPTED);rows=[]
 for name,p in originals.items():
  m=meta(p);assert p.resolve()==p and stat.S_ISREG(m["mode"]) and m["links"]==1
  assert sha(p)==EXPECTED[name]
  rows.append({"attempt":name,"originalPath":str(p),"sha256":EXPECTED[name],**m})
 save(DEST/"original-manifest.json",{"files":rows,"acceptedProductUnchanged":{"path":str(ACCEPTED),"sha256":ACCEPTED_SHA,**accepted_meta}})
 before={s:shutil.disk_usage(s).free for s in ["/","/mnt/development"]}
 completed=[]
 for row in rows:
  p=Path(row["originalPath"]);archive=DEST/(row["attempt"]+"-cutover-core.test.xz")
  assert shutil.disk_usage(ROOT).free>2*1024**3+128*1024**2,"preserve physical root reserve"
  start=time.time()
  with p.open("rb") as src, archive.open("xb") as target:
   compressor=lzma.LZMACompressor(format=lzma.FORMAT_XZ,preset=6,check=lzma.CHECK_SHA256)
   for b in iter(lambda:src.read(1024*1024),b""):
    target.write(compressor.compress(b))
    assert shutil.disk_usage(ROOT).free>=2*1024**3,"physical root reserve"
   target.write(compressor.flush());target.flush();os.fsync(target.fileno())
  compression_seconds=time.time()-start
  restored_hash=hashlib.sha256();restored_bytes=0
  with lzma.open(archive,"rb") as restored:
   for b in iter(lambda:restored.read(1024*1024),b""):restored_hash.update(b);restored_bytes+=len(b)
  assert restored_hash.hexdigest()==row["sha256"] and restored_bytes==row["bytes"]
  archive_row={"path":str(archive),"sha256":sha(archive),"bytes":archive.stat().st_size,"algorithm":"XZ/LZMA2 preset 6 with SHA256 check",
    "compressionSeconds":compression_seconds,"original":row,"decompressedSHA256":restored_hash.hexdigest(),"decompressedBytes":restored_bytes,
    "preservesOriginalFailure":True,"notAcceptedTestProduct":True}
  assert not live({str(p) for p in originals.values()})
  current=meta(p)
  assert all(current[k]==row[k] for k in ("bytes","mtimeNS","mode","inode","device","links"))
  assert sha(p)==row["sha256"]
  # The verified compressed representation and custody pointer are durable before
  # the redundant uncompressed representation is retired.
  save(DEST/(row["attempt"]+"-verified-custody.json"),archive_row)
  save(Path(str(p)+".custody.json"),archive_row)
  p.unlink()
  completed.append(archive_row)
  save(DEST/(row["attempt"]+"-completed.json"),{"retiredUncompressedDuplicate":True,"archive":archive_row,"free":{s:shutil.disk_usage(s).free for s in ["/","/mnt/development"]}})
  print(json.dumps({"attempt":row["attempt"],"savedBytes":row["bytes"]-archive_row["bytes"],"compressionSeconds":compression_seconds}),flush=True)
 assert sha(ACCEPTED)==ACCEPTED_SHA
 accepted_after=meta(ACCEPTED)
 assert all(accepted_after[k]==accepted_meta[k] for k in ("bytes","mtimeNS","mode","inode","device","links"))
 result={"status":"PASS_VERIFIED_LOSSLESS_LOCAL_FAILED_PRODUCT_CUSTODY","files":completed,"acceptedAttempt6ExecutableUnchanged":True,
   "sourceAccountsLogsOtherEvidenceUntouched":True,"before":before,"after":{s:shutil.disk_usage(s).free for s in ["/","/mnt/development"]},
   "savedBytes":sum(x["original"]["bytes"]-x["bytes"] for x in completed),"completedAt":time.time()}
 save(DEST/"receipt.json",result);print(json.dumps({k:v for k,v in result.items() if k!="files"}|{"receiptSHA256":sha(DEST/"receipt.json")}),flush=True)
if __name__=="__main__":main()
