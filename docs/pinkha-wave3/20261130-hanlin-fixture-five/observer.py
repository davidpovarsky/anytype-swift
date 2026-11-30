import os,sys,json,subprocess,signal,time,hashlib,selectors,pathlib
sys.dont_write_bytecode=True
RUN="46347532831"
SOURCE="aa992d9685af97c45ab15891eed3f6ea3d17293a"
OUT=pathlib.Path("/mnt/development/projects/anytype-wave3-evidence/20261130-hanlin-fixture-watch-46347532831-1")
LIMIT=2*1024*1024
def mem():
 for line in pathlib.Path("/proc/meminfo").read_text().splitlines():
  if line.startswith("MemAvailable:"):return int(line.split()[1])*1024
 raise RuntimeError("MemAvailable absent")
def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False
started=time.monotonic();signals=[];p=None;buf=bytearray();failure=None
r={"schema":"pinkha-root-exact-hanlin-lifetime-paired-observer-v1","run":RUN,"source":SOURCE,"startedUnix":time.time(),"remoteCancellation":False}
try:
 if mem()<512*1024*1024:raise RuntimeError("fresh observer memory floor")
 OUT.mkdir(parents=True,exist_ok=False)
 argv=["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh","run","watch",RUN,"--repo","davidpovarsky/hanlin-ai","--exit-status","--compact","--interval","30"]
 r["argv"]=argv
 p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True)
 r["pid"]=r["pgid"]=p.pid
 os.set_blocking(p.stdout.fileno(),False);sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ)
 while sel.get_map():
  if time.monotonic()-started>3570:raise RuntimeError("observer deadline; remote workflow not cancelled")
  if mem()<256*1024*1024:raise RuntimeError("live observer memory floor; remote workflow not cancelled")
  for key,_ in sel.select(timeout=1):
   part=os.read(key.fileobj.fileno(),65536)
   if not part:sel.unregister(key.fileobj);continue
   if len(buf)+len(part)>LIMIT:raise RuntimeError("observer output cap")
   buf.extend(part)
  if p.poll() is not None and not sel.get_map():break
 p.wait(timeout=3);sel.close()
 r["returncode"]=p.returncode
except BaseException as e:failure=type(e).__name__+": "+str(e)
finally:
 if p is not None:
  for sig in (signal.SIGTERM,signal.SIGKILL):
   if absent(p.pid):break
   signals.append(int(sig))
   try:os.killpg(p.pid,sig)
   except ProcessLookupError:pass
   try:p.wait(timeout=3)
   except subprocess.TimeoutExpired:pass
  r["allKnownGroupsClosed"]=absent(p.pid)
 else:r["allKnownGroupsClosed"]=True
 r.update(failure=failure,signals=signals,elapsedSeconds=time.monotonic()-started,finishedUnix=time.time())
 if OUT.exists():
  log=OUT/"watch.original.log";log.write_bytes(buf)
  r["original"]={"path":str(log),"bytes":len(buf),"sha256":hashlib.sha256(buf).hexdigest()}
 r["originalOutput"]=buf.decode("utf-8","replace")
 r["status"]="PASS_REMOTE_WORKFLOW" if r.get("returncode")==0 and failure is None and r["allKnownGroupsClosed"] else "REMOTE_WORKFLOW_FAILED_OR_OBSERVER_STOPPED"
 if OUT.exists():(OUT/"receipt.json").write_text(json.dumps(r,indent=2)+"\n")
 print(json.dumps(r))
sys.exit(0 if r["status"]=="PASS_REMOTE_WORKFLOW" else 1)
