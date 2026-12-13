import pathlib,subprocess,json,os,time,datetime,hashlib,signal
BASE=pathlib.Path("/mnt/development/projects/notebook-native-rich-readonly-daniel-3ebed39c")
E=BASE/"dependency-acquisition01";E.mkdir()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(n,v):(E/n).write_text(json.dumps(v,indent=2)+"\n")
mem=int(next(x.split()[1] for x in pathlib.Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
fs=os.statvfs(BASE);free=fs.f_bavail*fs.f_frsize
entry={"at":now(),"pid":os.getpid(),"pgid":os.getpgrp(),"birthTicks":int(pathlib.Path("/proc/self/stat").read_text().rpartition(") ")[2].split()[19]),"availableRAMBytes":mem,"availableDiskBytes":free,"ownRAMBytes":805306368,"ownNewBytes":536870912,"timeoutSeconds":210,"sourceOnly":True}
save("ENTRY.json",entry)
assert mem>=2684354560 and free>=3758096384,("NOT_ENTERED_CAPACITY",mem,free)
repos=BASE/"mirrors";repos.mkdir()
env={**os.environ,"GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"}
commands=[]
def present(pg):
 try:os.killpg(pg,0);return True
 except ProcessLookupError:return False
def run(label,args,cwd=None,timeout=60):
 out=E/(label+".stdout");err=E/(label+".stderr")
 with out.open("wb") as o,err.open("wb") as e:
  p=subprocess.Popen(args,cwd=cwd,env=env,stdout=o,stderr=e,start_new_session=True)
  row={"label":label,"argv":args,"cwd":str(cwd) if cwd else None,"pid":p.pid,"pgid":p.pid,"at":now()}
  save(label+"-ENTRY.json",row)
  try:rc=p.wait(timeout=timeout)
  except subprocess.TimeoutExpired:
   os.killpg(p.pid,signal.SIGTERM)
   try:rc=p.wait(timeout=5)
   except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);rc=p.wait(timeout=5)
   row["timedOut"]=True
  observations=[]
  for _ in range(2):observations.append({"at":now(),"groupPresent":present(p.pid)});time.sleep(.2)
  row.update(rc=rc,observations=observations,stdoutSHA256=hashlib.sha256(out.read_bytes()).hexdigest(),stderrSHA256=hashlib.sha256(err.read_bytes()).hexdigest())
  commands.append(row);save(label+"-RESULT.json",row)
  assert not any(x["groupPresent"] for x in observations),("OWN_GROUP_NOT_CLOSED",label,p.pid)
  assert rc==0 and not row.get("timedOut"),("COMMAND_FAILED",label,rc,err.read_text()[-2000:])
 return out.read_text()
inputs=[
 ("swift-crypto","https://github.com/apple/swift-crypto.git","refs/tags/3.12.3","refs/tags/3.12.3","e8d6eba1fef23ae5b359c46b03f7d94be2f41fed"),
 ("swift-asn1","https://github.com/apple/swift-asn1.git","refs/tags/1.7.6","refs/tags/1.7.6","811e7af3a1829600a9bc34e03ff70d2e849c28c7"),
 ("TorahInspectorKit","/mnt/development/projects/notebook-torah-fc4-consumer-daniel","fc4b0aca347e6ad9f9172231b3f06d0fba184fea","refs/heads/pinned-fc4","fc4b0aca347e6ad9f9172231b3f06d0fba184fea")
]
result={"status":"FAILED","entry":entry}
try:
 locks=[]
 for name,url,fetch,target,sha in inputs:
  repo=repos/(name+".git")
  run(name+"-init",["git","init","--bare",str(repo)])
  run(name+"-fetch",["git","-c","pack.threads=1","fetch","--depth=1","--no-tags",url,fetch+":"+target],repo,60)
  actual=run(name+"-revision",["git","rev-parse",target+"^{commit}"],repo,10).strip()
  assert actual==sha,("REVISION_MISMATCH",name,actual,sha)
  raw=run(name+"-manifest",["git","show",sha+":Package.swift"],repo,10)
  locks.append({"name":name,"source":url,"ref":target,"revision":sha,"mirror":str(repo),"manifestSHA256":hashlib.sha256(raw.encode()).hexdigest()})
 save("VERIFIED-ORIGINAL-DEPS.json",locks)
 result.update(status="PASS",dependencies=locks)
except Exception as error:result["error"]=repr(error)
result.update(at=now(),commands=commands,ownedGroupsClosed=all(not x["groupPresent"] for c in commands for x in c["observations"]),nativeRun=False)
save("RESULT.json",result);print(json.dumps({"status":result["status"],"error":result.get("error"),"commands":len(commands),"result":str(E/"RESULT.json"),"ownedGroupsClosed":result["ownedGroupsClosed"]}))
