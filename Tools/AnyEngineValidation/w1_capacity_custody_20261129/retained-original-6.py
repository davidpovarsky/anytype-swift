import os,json,subprocess,hashlib,re,time,shutil
from pathlib import Path
import sys
h=Path("/mnt/development/projects/worktrees/anytype-cutover-final-20261127/Tools/TorahNativeOperations/legacy_cutover");sys.path.insert(0,str(h))
import qualify_current8ac_core as b
import continue_current8ac_core as c
r=c.BASE.parent/"rpc-cache-dry-plan1";assert not r.exists();os.umask(0o077);r.mkdir(mode=0o700)
source=c.BASE/"source";manifest=json.loads(b.pinned(h/"rpc-source-candidate.json","75f44277c8c5b3f89c5f9e1ed28e443658dd38a72bd573edc18a95f61e42dd48").read_text())
q=json.loads(b.pinned(h/"native-core-current8ac-qualified.json",manifest["coreManifestSHA256"]).read_text());mapping={}
for rel,row in q["sourceFiles"].items():
 original=source/"heart"/rel
 if b.row(original)!=row:
  p=h/"overlay"/rel;assert b.row(p)==row;out=r/"inputs"/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out);mapping[str(original)]=str(out)
for rel,row in manifest["files"].items():
 p=h/"overlay"/rel;assert b.row(p)==row["after"];original=source/"heart"/rel;assert (b.row(original) if original.exists() else None)==row["before"]
 out=r/"inputs"/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out);mapping[str(original)]=str(out)
overlay=r/"go-overlay.json";b.save(overlay,{"Replace":mapping});tmp=r/"tmp";tmp.mkdir()
env=dict(os.environ,GOWORK=str(source/"go.work"),GOTOOLCHAIN="local",GOMAXPROCS="2",GOMEMLIMIT="2GiB",GOCACHE=str(b.CACHE),CGO_ENABLED="1",CGO_LDFLAGS="-L"+str(source/"heart/deps/libs/linux-arm64-musl"),GOTMPDIR=str(tmp),TMPDIR=str(tmp),GOFLAGS="",GOEXPERIMENT="",GOPROXY="off")
commands=[];used=set()
for mode,pkg in [("core","./core"),("host","./core/block/editor/torahops"),("byte","./clientlibrary/service")]:
 argv=[str(b.GO),"test","-c","-n","-mod=readonly","-p","1","-overlay",str(overlay),"-tags=pinkha_loaded_account_witness,pinkha_cutover_acceptance","-o",str(r/("UNEXECUTED-"+mode+".test")),pkg]
 start=time.time()
 with (r/(mode+".log")).open("wb") as out:p=subprocess.run(argv,cwd=source/"heart",env=env,stdout=out,stderr=subprocess.STDOUT,timeout=100)
 log=(r/(mode+".log")).read_text()
 used.update(re.findall(re.escape(str(b.CACHE))+r"/[0-9a-f]{2}/[0-9a-f]{64}-d(?:/[A-Za-z0-9_.-]+)?",log))
 commands.append({"mode":mode,"argv":argv,"exitCode":p.returncode,"seconds":time.time()-start,"logSHA256":b.sha(r/(mode+".log"))})
 if p.returncode:break
result={"status":"PASS_DRY_PLAN_ONLY_NO_BUILD" if len(commands)==3 and all(x["exitCode"]==0 for x in commands) else "FAIL_DRY_PLAN","commands":commands,"usedCachePayloads":sorted(used),"manifestSHA256":b.sha(h/"rpc-source-candidate.json"),"testExecution":False,"compilerCommandsExecuted":False,"free":{x:shutil.disk_usage(x).free for x in ["/","/mnt/development"]}}
b.save(r/"receipt.json",result);print(json.dumps({k:v for k,v in result.items() if k not in ("commands","usedCachePayloads")}|{"usedCachePayloadCount":len(used),"commands":[{"mode":x["mode"],"exitCode":x["exitCode"],"seconds":x["seconds"]} for x in commands],"receiptSHA256":b.sha(r/"receipt.json")}))
