import os,sys,time,json,subprocess,signal,hashlib,shutil
sys.dont_write_bytecode=True
WT="/mnt/development/projects/worktrees/anytype-final-integration-20261125"
EXPECTED="415b3a196d1bb3f45e20a1c2dc788d736f6e7dd7"
TARGET="4f6c8b39c62f38e1dc7aa8db31299c1c75c2039a"
BRANCH="codex/chatgpt-wave15-final-20261125"
R={"schema":"pinkha-root-preserving-canonical-worktree-ff-v1","status":"RUNNING","commands":[],"writes":"NONE; read current canonical identity and original untracked work","failure":None}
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
 need(git("exact-owned-branch",["branch","--show-current"]).decode().strip()==BRANCH,"owned branch")
 need(git("current-head",["rev-parse","HEAD"]).decode().strip()==TARGET,"current canonical head")
 need(git("current-tree",["rev-parse","HEAD^{tree}"]).decode().strip()=="d888dc485a96a082b0d40df1c86d901f9cdfc890","exact merged tree")
 status=git("current-status",["status","--porcelain=v1","--untracked-files=all","-z"])
 rows=[x for x in status.decode().split("\0") if x]
 need(set(rows)==set("?? "+p for p in PATHS),"unexpected tracked or untracked work")
 R["preservedUntracked"]=preserved()
 expected={"Tools/Hanlin/__pycache__/prepare_sdk.cpython-312.pyc":{"bytes":7933,"mode":33188,"sha256":"acf60806a0b9d1b574349fd36f1c38c5cace6bc09b75c495ce72bf9f9e7ef6b5"},"Tools/Hanlin/__pycache__/wave15_core_profile.cpython-312.pyc":{"bytes":13366,"mode":33188,"sha256":"d8f7ec2fe7abc11384b33673358f59393bb8f36b9d065ccbd301cc513f70ef1f"},"Tools/MiniApps/__pycache__/owner_signing.cpython-312.pyc":{"bytes":6008,"mode":33188,"sha256":"0ec640cfc3f7460460eae9e698e090e4e4fdf8828d54fd8f582c5d06f90048dc"},"Tools/PinkhaSimulatorGate/__pycache__/retain_current_composition_controls.cpython-312.pyc":{"bytes":16501,"mode":33204,"sha256":"a72ba1890db6d163cb89da6609ca5778a715e03fb6c5efdfad35bf281273fb47"}}
 need(R["preservedUntracked"]==expected,"whole original untracked content and modes")
 R["status"]="PASS_READ_ONLY_CURRENT_CANONICAL_AND_PRESERVED_WORK"
except BaseException as e:R["status"]="FAIL_PRESERVED_NO_RESET";R["failure"]={"type":type(e).__name__,"message":str(e)}
finally:
 R["elapsedSeconds"]=time.monotonic()-START;R["finishedUnix"]=time.time();R["allKnownGroupsClosed"]=all(x.get("allKnownGroupsClosed") for x in R["commands"])
 print(json.dumps(R,sort_keys=True,separators=(",",":")))
sys.exit(0 if R["failure"] is None and R["allKnownGroupsClosed"] else 1)
