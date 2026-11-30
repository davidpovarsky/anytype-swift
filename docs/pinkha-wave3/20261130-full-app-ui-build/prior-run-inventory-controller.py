import os,sys,json,subprocess,signal,time,hashlib
sys.dont_write_bytecode=True
argv=["/usr/sbin/runuser","-u","ubuntu","--","/usr/local/bin/gh","run","list","--repo","davidpovarsky/anytype-swift","--workflow","pinkha-current-native-build.yml","--branch","codex/chatgpt-wave15-final-20261125","--limit","8","--json","databaseId,headSha,status,conclusion,createdAt,url"]
r={"schema":"pinkha-owned-read-only-current-app-run-inventory-v1","argv":argv}
def absent(pid):
 try:os.killpg(pid,0)
 except ProcessLookupError:return True
 except PermissionError:return False
 return False
p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
r["pid"]=r["pgid"]=p.pid
try:
 out,err=p.communicate(timeout=25)
 r.update(returncode=p.returncode,stdout=out.decode(),stderr=err.decode(),stdoutSHA256=hashlib.sha256(out).hexdigest())
except BaseException as e:
 r["failure"]=str(e)
 for sig in (signal.SIGTERM,signal.SIGKILL):
  if absent(p.pid):break
  try:os.killpg(p.pid,sig)
  except ProcessLookupError:pass
  try:p.wait(timeout=2)
  except subprocess.TimeoutExpired:pass
finally:r["allKnownGroupsClosed"]=absent(p.pid)
print(json.dumps(r))
sys.exit(0 if p.returncode==0 and r["allKnownGroupsClosed"] else 1)
