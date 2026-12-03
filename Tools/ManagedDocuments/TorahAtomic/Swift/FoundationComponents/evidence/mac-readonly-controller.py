import os,pwd,json,subprocess,hashlib,stat
from pathlib import Path
from datetime import datetime,timezone
out={"contract":"pro02-torah-foundation-read-only-observation-v1","utc":datetime.now(timezone.utc).isoformat(),"allocation":False,"staging":False,"resolver":False,"compiler":False,"tests":False}
out["identity"]={"uid":os.getuid(),"euid":os.geteuid(),"user":pwd.getpwuid(os.getuid()).pw_name}
if out["identity"] != {"uid":501,"euid":501,"user":"m1"}:
 print(json.dumps(out)); raise SystemExit(4)
root=Path("/Users/m1/builds/pro02-unified-documents-sdk-20261201")
out["workspace"]={"path":str(root),"exists":root.is_dir(),"symlink":root.is_symlink()}
if not root.is_dir() or root.is_symlink():
 print(json.dumps(out)); raise SystemExit(5)
def run(args,timeout=5):
 try:
  p=subprocess.run(args,capture_output=True,text=True,timeout=timeout)
  return {"args":args,"exit":p.returncode,"stdout":p.stdout[:5000],"stderr":p.stderr[:1000]}
 except Exception as e: return {"args":args,"error":type(e).__name__}
out["resources"]={
"disk":run(["/bin/df","-k","/System/Volumes/Data"]),
"swap":run(["/usr/sbin/sysctl","vm.swapusage"]),
"memory":run(["/usr/bin/memory_pressure","-Q"])}
lock=root/"pro02-source-component.lock"
out["lock"]={"path":str(lock),"exists":lock.exists(),"symlink":lock.is_symlink(),"acquired":False}
if lock.exists():
 st=lock.stat()
 out["lock"].update(uid=st.st_uid,mode=oct(stat.S_IMODE(st.st_mode)),bytes=st.st_size,inode=st.st_ino,holders=run(["/usr/sbin/lsof","-F","pcu",str(lock)]))
out["cache"]={"path":str(root/".build-sdk"),"diskUsage":run(["/usr/bin/du","-sk",str(root/".build-sdk")],12)}
out["inputs"]={}
for rel in ["run-source-swift-r1.py","run-source-swift-r2.py","source.json","Modules/PinkhaAnyEngine/Package.resolved","Modules/PinkhaAnyIntegration/Package.resolved","Modules/PinkhaAnyHost/Package.resolved","Modules/PinkhaKit/Package.swift"]:
 p=root/rel
 v={"exists":p.is_file(),"symlink":p.is_symlink()}
 if p.is_file() and not p.is_symlink():
  b=p.read_bytes();v.update(bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
  if p.name=="source.json":
   j=json.loads(b);v.update(sourceCommit=j.get("sourceCommit"),roots=j.get("roots"),fileCount=len(j.get("files",{})))
  elif p.name=="Package.resolved":
   v["pins"]=json.loads(b).get("pins",[])
 out["inputs"][rel]=v
out["checkouts"]={}
for name in ["swift-asn1","swift-crypto","TorahInspectorKit"]:
 p=root/".build-sdk/checkouts"/name
 out["checkouts"][name]={"exists":p.is_dir(),"revision":run(["/usr/bin/git","-C",str(p),"rev-parse","HEAD"]) if p.is_dir() else None}
out["finishedUTC"]=datetime.now(timezone.utc).isoformat()
print(json.dumps(out,ensure_ascii=True))
