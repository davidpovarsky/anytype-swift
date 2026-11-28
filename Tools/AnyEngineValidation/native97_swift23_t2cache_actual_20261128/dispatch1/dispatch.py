import os,sys,stat,hashlib,json
from pathlib import Path
path=Path("/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/qualify_native97.py")
before=path.lstat()
if not (stat.S_ISREG(before.st_mode) and stat.S_IMODE(before.st_mode)==0o600 and before.st_uid==before.st_gid==0 and before.st_nlink==1 and before.st_size==184363):
 raise RuntimeError("exact installed native controller identity")
fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NOATIME|os.O_CLOEXEC)
try:
 if os.fstat(fd)!=before: raise RuntimeError("native source fd identity")
 parts=[]; total=0
 while total<=184363:
  part=os.read(fd,min(65536,184364-total))
  if not part: break
  parts.append(part); total+=len(part)
 source=b"".join(parts)
 if len(source)!=184363 or hashlib.sha256(source).hexdigest()!="f4e0c02dbba932e6e1f48eb64318546ab6dcf47c590b7f2cf04b96ee1a938cc3":
  raise RuntimeError("exact reviewed native controller whole pin")
 if os.fstat(fd)!=before or path.lstat()!=before: raise RuntimeError("native source changed during dispatch")
finally: os.close(fd)
sys.argv=json.loads("[\"/mnt/development/projects/evidence/pinkha-e-native97-t2cache-preparation-20261128-attempt1/qualify_native97.py\",\"--root\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/runtime-attempt9\",\"--source-receipt\",\"/mnt/development/projects/evidence/pinkha-e-final-engine-20261127/source-attempt4/receipt.json\",\"--source-receipt-sha\",\"e876995e703a76c7efa64da988f589e5403fd5d8d9f8ea025f54ceda42235b7a\",\"--module-receipt-sha\",\"2b27161c3da95b8a03cd7c77232eeb8504ffde1c2e3c131c39b866baf2a9cc20\",\"--historical-custody-sha\",\"3fc3a93c7bcb799b11618f77af13c5c56d81c7f74a04afc67f208bda02c84f38\",\"--source-completion-sha\",\"7dabe2c823d4c5f07884ff84dc98b5cb86c6b22f239369d3867e24b22073309c\"]")
scope={"__name__":"__main__","__file__":str(path),"__package__":None}
exec(compile(source,str(path),"exec"),scope,scope)
