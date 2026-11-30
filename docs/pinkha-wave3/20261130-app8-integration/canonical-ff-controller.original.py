import os,sys,time,json,subprocess,signal,hashlib,shutil
sys.dont_write_bytecode=True
WT="/mnt/development/projects/worktrees/anytype-final-integration-20261125"
EXPECTED="415b3a196d1bb3f45e20a1c2dc788d736f6e7dd7"
TARGET="4f6c8b39c62f38e1dc7aa8db31299c1c75c2039a"
BRANCH="codex/chatgpt-wave15-final-20261125"
R={"schema":"pinkha-root-preserving-canonical-worktree-ff-v1","status":"RUNNING","commands":[],"writes":"one exact fetch and fast-forward merge only","failure":None}
START=time.monotonic()
PATHS=["Tools/Hanlin/__pycache__/prepare_sdk.cpython-312.pyc","Tools/Hanlin/__pycache__/wave15_core_profile.cpython-312.pyc","Tools/MiniApps/__pycache__/owner_signing.cpython-312.pyc","Tools/PinkhaSimulatorGate/__pycache__/retain_current_composition_controls.cpython-312.pyc"]
def need(x,m):
 if not x:raise ValueError(m)
def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False
def git(label,args,seconds=30):
 need(time.monotonic()-START<120,"120s work deadline")
 cmd=["git","-c","safe.directory="+WT,"-C",WT]+args
 row={"label":label,"argv":cmd};R["commands"].append(row)
 p=subprocess.Popen(cmd,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
 row["pgid"]=p.pid
 try:
  out,_=p.communicate(timeout=min(seconds,max(1,120-(time.monotonic()-START))))
 except BaseException:
  for sig in (signal.SIGTERM,signal.SIGKILL):
   if absent(p.pid):break
   try:os.killpg(p.pid,sig)
   except ProcessLookupError:pass
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:pass
  raise
 finally:row["allKnownGroupsClosed"]=absent(p.pid)
 need(len(out)<=524288,"bounded original git output")
 row.update(returncode=p.returncode,output=out.decode("utf-8","replace"),bytes=len(out),sha256=hashlib.sha256(out).hexdigest())
 need(p.returncode==0,label+" nonzero");need(row["allKnownGroupsClosed"],label+" owned group not closed")
 return out
def preserved():
 result={}
 for relative in PATHS:
  path=WT+"/"+relative;s=os.lstat(path);need(not os.path.islink(path) and os.path.isfile(path) and s.st_size<=2097152,"bounded original untracked file")
  with open(path,"rb") as f:value=f.read(2097153)
  need(len(value)==s.st_size,"whole untracked source")
  result[relative]={"bytes":len(value),"sha256":hashlib.sha256(value).hexdigest(),"mode":s.st_mode}
 return result
try:
 need(shutil.disk_usage(WT).free>=1073741824,"1GiB fresh headroom for complete W1 source/evidence history fetch plus131839848B newly tracked payload")
 need(git("exact-owned-branch",["branch","--show-current"]).decode().strip()==BRANCH,"owned branch")
 need(git("original-head",["rev-parse","HEAD"]).decode().strip()==EXPECTED,"original canonical head changed")
 status=git("original-status",["status","--porcelain=v1","--untracked-files=all","-z"])
 rows=[x for x in status.decode().split("\0") if x]
 need(set(rows)==set("?? "+p for p in PATHS),"unexpected tracked or untracked work; preserve and stop")
 R["beforeUntracked"]=preserved()
 git("fetch-only-final-ref",["fetch","--no-tags","--refmap=","origin","refs/heads/"+BRANCH+":refs/remotes/origin/"+BRANCH],50)
 need(git("fetched-exact-head",["rev-parse","refs/remotes/origin/"+BRANCH]).decode().strip()==TARGET,"remote final changed; stop before merge")
 git("old-head-is-ancestor",["merge-base","--is-ancestor",EXPECTED,TARGET])
 git("fast-forward-only",["merge","--ff-only",TARGET],30)
 need(git("final-head",["rev-parse","HEAD"]).decode().strip()==TARGET,"exact final canonical head")
 need(git("final-status",["status","--porcelain=v1","--untracked-files=all","-z"])==status,"original status preserved")
 R["afterUntracked"]=preserved();need(R["beforeUntracked"]==R["afterUntracked"],"whole untracked content/modes preserved")
 R["status"]="PASS_FAST_FORWARD_WITH_ALL_ORIGINAL_UNTRACKED_WORK"
except BaseException as e:R["status"]="FAIL_PRESERVED_NO_RESET";R["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
 R["elapsedSeconds"]=time.monotonic()-START;R["finishedUnix"]=time.time();R["allKnownGroupsClosed"]=all(x.get("allKnownGroupsClosed") for x in R["commands"])
 print(json.dumps(R,sort_keys=True,separators=(",",":")))
sys.exit(0 if R["failure"] is None and R["allKnownGroupsClosed"] else 1)
