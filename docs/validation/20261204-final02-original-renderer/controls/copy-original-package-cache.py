import pathlib,subprocess,json,hashlib,shutil,datetime,os,sys
src=pathlib.Path("/Users/m1/builds/pinkha-final02-current-20261203/source")
base=src.parent;own=pathlib.Path("/Users/m1/builds/pinkha-final02-original-renderer-23d3abb4-20261204");dst=own/"SourcePackages"
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
head=subprocess.run(["git","-C",str(src),"rev-parse","HEAD"],capture_output=True,text=True,check=True,timeout=5).stdout.strip()
if head!="0ef04123d753fa1beab0931182d427620bb56e2a":raise RuntimeError("frozen source changed")
if dst.exists():raise RuntimeError("private source cache already exists")
origin=base/"SourcePackages"
receipt={"schema":"pinkha-final02-renderer-package-cache-copy-v1","startedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"sourceCommit":head,"source":str(origin),"destination":str(dst),"argv":["/bin/cp","-cR",str(origin),str(dst)],"sourceWorkspaceStateSHA256":digest(origin/"workspace-state.json"),"freeBytesBefore":shutil.disk_usage(src).free,"scope":"Private APFS COW clone of existing exact App80 package cache; no resolver, compiler, SDK or manifest changes."}
path=own/"evidence/package-cache-copy-r1.json";path.write_text(json.dumps(receipt,indent=2)+"\n")
with (own/"evidence/package-cache-copy-r1.stdout.log").open("xb") as out,(own/"evidence/package-cache-copy-r1.stderr.log").open("xb") as err:
 try:code=subprocess.run(receipt["argv"],stdout=out,stderr=err,timeout=120).returncode
 except subprocess.TimeoutExpired:code=124
receipt["exitCode"]=code;receipt["finishedAtUTC"]=datetime.datetime.now(datetime.timezone.utc).isoformat();receipt["freeBytesAfter"]=shutil.disk_usage(src).free
receipt["sourceWorkspaceStateAfterSHA256"]=digest(origin/"workspace-state.json")
receipt["privateWorkspaceStateSHA256"]=digest(dst/"workspace-state.json") if (dst/"workspace-state.json").is_file() else None
receipt["sourceWorkspaceStateUnchanged"]=receipt["sourceWorkspaceStateSHA256"]==receipt["sourceWorkspaceStateAfterSHA256"]
receipt["workspaceStateByteEqual"]=receipt["sourceWorkspaceStateSHA256"]==receipt["privateWorkspaceStateSHA256"]
receipt["status"]="COPIED_NOT_RESOLVED" if code==0 and receipt["sourceWorkspaceStateUnchanged"] and receipt["workspaceStateByteEqual"] else "FAILED"
path.write_text(json.dumps(receipt,indent=2)+"\n")
print(json.dumps({"receipt":str(path),"sha256":digest(path),**receipt,"stderr":(own/"evidence/package-cache-copy-r1.stderr.log").read_text()[-1000:]}))
sys.exit(0 if receipt["status"]=="COPIED_NOT_RESOLVED" else 1)
