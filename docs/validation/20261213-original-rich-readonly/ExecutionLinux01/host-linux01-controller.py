import pathlib,subprocess,json,os,time,datetime,hashlib,signal
BASE=pathlib.Path("/mnt/development/projects/notebook-native-rich-readonly-daniel-3ebed39c")
SOURCE=BASE/"source91ec"; PACKAGE=SOURCE/"Modules/PinkhaAnyHost"; E=BASE/"host-linux01";E.mkdir()
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat()
def save(n,v):(E/n).write_text(json.dumps(v,indent=2)+"\n")
def mem():return int(next(x.split()[1] for x in pathlib.Path("/proc/meminfo").read_text().splitlines() if x.startswith("MemAvailable:")))*1024
def free():
 s=os.statvfs(BASE);return s.f_bavail*s.f_frsize
def size(root):
 total=0
 for p,d,f in os.walk(root):
  for n in f:
   try:total+=os.lstat(os.path.join(p,n)).st_size
   except FileNotFoundError:pass
 return total
entry={"at":now(),"pid":os.getpid(),"pgid":os.getpgrp(),"birthTicks":int(pathlib.Path("/proc/self/stat").read_text().rpartition(") ")[2].split()[19]),"source":"74af11991e595e39188e835d03ab8c62fec77bf7","ownRAMBytes":2147483648,"ownNewBytes":1073741824,"osDiskMarginBytes":2147483648,"timeoutSeconds":420,"availableRAMBytes":mem(),"freeDiskBytes":free(),"unit":os.environ.get("SYSTEMD_UNIT")}
save("ENTRY.json",entry)
assert entry["availableRAMBytes"]>=5368709120 and entry["freeDiskBytes"]>=3489660928,("NOT_ENTERED_CAPACITY",entry["availableRAMBytes"],entry["freeDiskBytes"])
for n in ["scratch","cache","configuration","security","tmp","modules","clang"]:(E/n).mkdir()
env={**os.environ,"PATH":"/mnt/development/tools/swift-6.4.3-RELEASE-ubuntu24.04/usr/bin:"+os.environ["PATH"],"TMPDIR":str(E/"tmp"),"XDG_CACHE_HOME":str(E/"cache"),"SWIFTPM_MODULECACHE_OVERRIDE":str(E/"modules"),"CLANG_MODULE_CACHE_PATH":str(E/"clang"),"GIT_TERMINAL_PROMPT":"0","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"}
swift="/mnt/development/tools/swift-6.4.3-RELEASE-ubuntu24.04/usr/bin/swift"
common=["--package-path",str(PACKAGE),"--scratch-path",str(E/"scratch"),"--cache-path",str(E/"cache"),"--config-path",str(E/"configuration"),"--security-path",str(E/"security")]
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
tracked=subprocess.run(["git","ls-files","-z","Modules"],cwd=SOURCE,capture_output=True,check=True).stdout.split(b"\0")
inputs={os.fsdecode(p):digest(SOURCE/os.fsdecode(p)) for p in tracked if p and (SOURCE/os.fsdecode(p)).is_file()}
save("INPUTS-BEFORE.json",inputs)
commands=[];allgroups=[];start=time.monotonic();startBytes=size(E)
def present(pg):
 try:os.killpg(pg,0);return True
 except ProcessLookupError:return False
def run(label,args,limit):
 out=E/(label+".stdout");err=E/(label+".stderr")
 with out.open("wb") as o,err.open("wb") as e:
  p=subprocess.Popen(args,cwd=PACKAGE,env=env,stdout=o,stderr=e,start_new_session=True)
  row={"label":label,"argv":args,"pid":p.pid,"pgid":p.pid,"at":now()};allgroups.append(p.pid);save(label+"-ENTRY.json",row);t=time.monotonic();reason=None;observations=[]
  while p.poll() is None:
   elapsed=time.monotonic()-t;growth=size(E)-startBytes;available=free()
   observations.append({"at":now(),"elapsed":elapsed,"newBytes":growth,"freeDiskBytes":available})
   if elapsed>=limit or time.monotonic()-start>=400:reason="OWNED_TIME_LIMIT"
   elif growth>entry["ownNewBytes"]:reason="OWNED_NEW_LIMIT"
   elif available<entry["osDiskMarginBytes"]:reason="DISK_MARGIN_CHANGED"
   if reason:
    os.killpg(p.pid,signal.SIGTERM)
    for _ in range(10):
     if not present(p.pid):break
     time.sleep(.5)
    if present(p.pid):os.killpg(p.pid,signal.SIGKILL)
    break
   time.sleep(2)
  rc=p.wait(timeout=10)
  post=[]
  for _ in range(2):post.append({"at":now(),"groupPresent":present(p.pid)});time.sleep(.2)
  row.update(rc=rc,elapsedSeconds=time.monotonic()-t,stopReason=reason,post=post,stdoutSHA256=digest(out),stderrSHA256=digest(err))
  commands.append(row);save(label+"-OBSERVATIONS.json",observations);save(label+"-RESULT.json",row)
  assert not any(x["groupPresent"] for x in post),("OWN_GROUP_NOT_CLOSED",p.pid)
  assert rc==0 and reason is None,("COMMAND_FAILED",label,rc,reason,err.read_text()[-3500:])
 return out.read_text()
result={"status":"FAILED","entry":entry,"scope":"original production package client/decoder tests on Linux; no native storage or Apple"}
try:
 for name,url in [("swift-crypto","https://github.com/apple/swift-crypto.git"),("swift-asn1","https://github.com/apple/swift-asn1.git"),("TorahInspectorKit","https://github.com/davidpovarsky/TorahInspectorKit.git")]:
  run("mirror-"+name,[swift,"package",*common,"config","set-mirror","--original",url,"--mirror",(BASE/"mirrors"/(name+".git")).as_uri()],20)
 run("resolve",[swift,"package",*common,"resolve","--skip-update"],90)
 run("host9",[swift,"test",*common,"--skip-update","--jobs","2","--filter","AnyManagedRichReadTests|AnyStructuralRichReadTests.testTypedReadComparisonRejectsStyleOnlyDriftWithTheSameNativeWindow"],300)
 result["status"]="COMMANDS_EXITED_ZERO_PENDING_RAW_QUALIFICATION"
except Exception as error:result["error"]=repr(error)
after={p:digest(SOURCE/p) for p in inputs}
save("INPUTS-AFTER.json",after)
result.update(at=now(),commands=commands,sourceUnchanged=inputs==after,knownGroups=allgroups,ownedGroupsClosed=all(not present(p) for p in allgroups),newBytes=size(E)-startBytes,freeDiskBytes=free())
save("RESULT.json",result);print(json.dumps({"status":result["status"],"error":result.get("error"),"sourceUnchanged":result["sourceUnchanged"],"groupsClosed":result["ownedGroupsClosed"],"newBytes":result["newBytes"],"result":str(E/"RESULT.json")}))
